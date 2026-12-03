"""Route planning and visit outcomes, separate from immutable field capture."""
import hashlib
import json
from datetime import datetime
from uuid import UUID

import frappe
from frappe.utils import getdate

from av_field.records import require_agent

OUTCOMES = {"Done", "Skipped", "Not Done", "Postponed"}
MANAGERS = {"Field Manager", "System Manager"}


def _manager():
    require_agent()
    if not MANAGERS.intersection(frappe.get_roles()):
        frappe.throw("A Field Manager is required", frappe.PermissionError)


def _can_read_stop(customer, address=None):
    return bool(
        customer
        and frappe.has_permission("Customer", "read", doc=customer)
        and (not address or frappe.has_permission("Address", "read", doc=address))
    )


def _can_read_route_stop(stop):
    address = stop.address
    if not address and stop.outlet:
        address = frappe.db.get_value("Field Customer Outlet", stop.outlet, "address")
    return _can_read_stop(stop.customer, address)


def _safe_text(value, name, limit=5000):
    if not isinstance(value, str) or len(value) > limit:
        frappe.throw(name + " must be text of at most " + str(limit) + " characters")
    return value.strip()


def _day(date):
    return getdate(date).strftime("%A")


@frappe.whitelist(methods=["POST"])
def generate_route(call_cycle, route_date, publish=0):
    """Generate an ordered day plan from a recurring weekly call cycle."""
    _manager()
    day = getdate(route_date)
    template = frappe.get_doc("Field Call Cycle", call_cycle, for_update=True)
    template.check_permission("read")
    if not template.active:
        frappe.throw("The call cycle is inactive")
    existing = frappe.db.get_value(
        "Field Route Plan", {"call_cycle": call_cycle, "route_date": day},
        "name", for_update=True,
    )
    if existing:
        frappe.throw("A route already exists for this cycle and date")
    stops = sorted(
        [r for r in template.stops if r.day_of_week == _day(day)],
        key=lambda r: (r.sequence, r.idx),
    )
    if not stops:
        frappe.throw("The call cycle has no stops on " + _day(day))
    from av_field.route_optimizer import _sales_address, _due
    from av_field.route_geo import RoutingError
    values = []
    seen = set()
    for item in stops:
        site_key = item.address or item.outlet
        if site_key in seen:
            frappe.throw("A visit location appears twice in the call cycle")
        seen.add(site_key)
        if item.address:
            if not item.customer:
                frappe.throw("Call Cycle Address stops require a Customer")
            try:
                customer, address, location = _sales_address(
                    item.customer, item.address, template.salesperson)
            except RoutingError as exc:
                frappe.throw(str(exc))
            if not _due(customer.name, address.name, day,
                        max(0, int(customer.get("field_visit_frequency_days") or 0))):
                continue
            values.append({
                "address": address.name, "customer": customer.name,
                "sequence": item.sequence, "planned_time": item.planned_time,
                "purpose": item.purpose, "status": "Pending",
            })
        else:
            # Existing deployed call cycles continue to work until migrated manually.
            outlet = frappe.get_doc("Field Customer Outlet", item.outlet)
            if not outlet.active or outlet.salesperson != template.salesperson:
                frappe.throw("Inactive or wrongly assigned legacy outlet")
            history = frappe.get_all(
                "Field Route Visit Log",
                filters={"outlet": outlet.name, "outcome": "Done"},
                fields=["recorded_at"], order_by="recorded_at desc", limit_page_length=1)
            frequency = max(0, int(outlet.visit_frequency_days or 0))
            if history and frequency and (day - getdate(history[0].recorded_at)).days < frequency:
                continue
            values.append({
                "outlet": outlet.name, "customer": outlet.customer,
                "sequence": item.sequence, "planned_time": item.planned_time,
                "purpose": item.purpose, "status": "Pending",
            })
    if not values:
        frappe.throw("No outlets are due for visits on this date")
    doc = frappe.get_doc({
        "doctype": "Field Route Plan",
        "route_date": day,
        "salesperson": template.salesperson,
        "zone": template.zone,
        "call_cycle": template.name,
        "status": "Published" if frappe.utils.cint(publish) else "Draft",
        "stops": values,
    })
    doc.insert()
    return {"name": doc.name, "count": len(values)}


@frappe.whitelist(methods=["GET"])
def my_routes(expected_user, after=""):
    """Cursor-paginated published plan snapshot for authenticated account's offline PWA."""
    require_agent()
    if expected_user != frappe.session.user:
        frappe.throw("Signed-in account changed", frappe.PermissionError)
    if not isinstance(after, str) or len(after) > 140:
        frappe.throw("Invalid cursor")
    filters = {"salesperson": frappe.session.user, "status": "Published"}
    if after:
        filters["name"] = [">", after]
    plans = frappe.get_all(
        "Field Route Plan", filters=filters,
        fields=["name", "route_date", "salesperson", "status", "zone"],
        order_by="name asc", limit_page_length=101,
    )
    more = len(plans) > 100
    rows = []
    for basic in plans[:100]:
        plan = frappe.get_doc("Field Route Plan", basic.name)
        if plan.salesperson != frappe.session.user or plan.status != "Published":
            continue
        stops = [s for s in sorted(plan.stops, key=lambda s: s.sequence)
                 if _can_read_route_stop(s)]
        rows.append({
            "name": plan.name,
            "route_date": str(plan.route_date),
            "zone": plan.zone,
            "status": plan.status,
            "stops": [{
                "name": s.name, "outlet": s.outlet, "address": s.address, "customer": s.customer,
                "sequence": s.sequence, "planned_time": str(s.planned_time or ""),
                "purpose": s.purpose, "status": s.status,
                "status_reason": s.status_reason,
                "action_taken": s.action_taken,
                "next_action": s.next_action,
                "next_action_date": str(s.next_action_date or ""),
                "postponed_to": str(s.postponed_to or ""),
            } for s in stops],
        })
    return {"rows": rows, "after": plans[99].name if more else None}


@frappe.whitelist(methods=["GET"])
def my_outlets(expected_user, after=""):
    """Return only eligible Address points for customers assigned to this User.

    Retain legacy outlets in the offline snapshot for pre-migration route plans.
    """
    from av_field.route_geo import RoutingError, point_from_geojson
    require_agent()
    if expected_user != frappe.session.user:
        frappe.throw("Signed-in account changed", frappe.PermissionError)
    if not isinstance(after, str) or len(after) > 140:
        frappe.throw("Invalid cursor")
    customers = frappe.get_list("Customer", limit_page_length=0,
        filters={"field_sales_user": frappe.session.user, "disabled": 0}, pluck="name")
    points = {}
    for customer in customers:
        addresses = frappe.get_all("Dynamic Link",
            filters={"parenttype": "Address", "link_doctype": "Customer", "link_name": customer},
            pluck="parent")
        for name in addresses:
            if name in points:
                continue
            address = frappe.get_doc("Address", name)
            if not address.has_permission("read") or not address.get("field_visit_enabled"):
                continue
            try:
                lon, lat = point_from_geojson(address.get("field_geojson"))
            except RoutingError:
                continue
            points[name] = {
                "name": name, "outlet_name": address.address_title or name,
                "latitude": lat, "longitude": lon,
                "visit_instructions": address.get("field_visit_instructions") or "",
                "customer": customer, "address": name,
            }
    # Legacy outlets are manager-owned, so Desk ownership rules cannot resolve
    # the mobile assignment. Scope the internal lookup to the active user.
    outlet = frappe.qb.DocType("Field Customer Outlet")
    legacy = (
        frappe.qb.from_(outlet)
        .select(outlet.name, outlet.outlet_name, outlet.latitude, outlet.longitude,
                outlet.visit_instructions, outlet.customer, outlet.address)
        .where((outlet.salesperson == frappe.session.user) & (outlet.active == 1))
        .run(as_dict=True)
    )
    for item in legacy:
        if item.name not in points and _can_read_stop(item.customer, item.address):
            points[item.name] = dict(item)
    names = [n for n in sorted(points) if n > after]
    page = names[:200]
    return {"rows": [points[n] for n in page], "after": page[-1] if len(names) > 200 else None}


@frappe.whitelist(methods=["POST"])
def record_outcome(operation, expected_user):
    """Idempotent offline outcome event; last accepted event updates the route row."""
    require_agent()
    if expected_user != frappe.session.user:
        frappe.throw("Signed-in account changed", frappe.PermissionError)
    op = frappe.parse_json(operation)
    if not isinstance(op, dict) or op.get("kind") != "route_outcome" or op.get("version") != 1:
        frappe.throw("Invalid route outcome contract")
    try:
        uid = str(UUID(op["id"]))
        when = datetime.fromisoformat(op["recorded_at"].replace("Z", "+00:00"))
        if not when.tzinfo:
            raise ValueError()
    except (KeyError, TypeError, ValueError, AttributeError):
        frappe.throw("A valid UUID and timezone-aware recorded timestamp are required")
    payload = op.get("payload")
    if not isinstance(payload, dict):
        frappe.throw("Missing outcome details")
    allowed = {"plan", "stop", "outcome", "reason", "action_taken",
               "next_action", "next_action_date", "postponed_to",
               "latitude", "longitude", "accuracy"}
    if set(payload) - allowed:
        frappe.throw("Unexpected outcome details")
    outcome = payload.get("outcome")
    if outcome not in OUTCOMES:
        frappe.throw("Invalid visit status")
    reason = _safe_text(payload.get("reason", ""), "Reason")
    action = _safe_text(payload.get("action_taken", ""), "Action")
    next_action = _safe_text(payload.get("next_action", ""), "Next action")
    if outcome in {"Skipped", "Not Done", "Postponed"} and not reason:
        frappe.throw("A reason is required when the visit was not completed")
    postponed = payload.get("postponed_to") or None
    if outcome == "Postponed" and not postponed:
        frappe.throw("Select the postponed date")
    if postponed:
        postponed = getdate(postponed)
    next_date = getdate(payload["next_action_date"]) if payload.get("next_action_date") else None
    lat, lon = payload.get("latitude"), payload.get("longitude")
    if (lat is None) != (lon is None):
        frappe.throw("GPS coordinates must be paired")
    accuracy = payload.get("accuracy")
    if lat is not None:
        try:
            lat, lon = float(lat), float(lon)
            accuracy = float(accuracy) if accuracy is not None else None
        except (TypeError, ValueError):
            frappe.throw("GPS values must be numeric")
        if not (-90 <= lat <= 90 and -180 <= lon <= 180) or (accuracy is not None and not 0 <= accuracy <= 100000):
            frappe.throw("GPS values are outside valid ranges")
    elif accuracy is not None:
        frappe.throw("Accuracy requires coordinates")
    digest = hashlib.sha256(json.dumps(op, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    fields = ["name", "salesperson", "payload_hash"]

    def acknowledgement(existing):
        if existing.salesperson != frappe.session.user or existing.payload_hash != digest:
            frappe.throw("Outcome ID already used with different data", frappe.PermissionError)
        return {"id": uid, "name": existing.name, "doctype": "Field Route Visit Log", "duplicate": True}

    filters = {"operation_id": uid}
    existing = frappe.db.get_value("Field Route Visit Log", filters, fields, as_dict=True)
    if existing:
        return acknowledgement(existing)
    # Lock the parent and its stop rows before checking state. A retry waiting
    # on this lock must read the previous transaction's acknowledgement.
    plan = frappe.get_doc("Field Route Plan", payload.get("plan"), for_update=True)
    if plan.salesperson != frappe.session.user:
        frappe.throw("This route is assigned to another salesperson", frappe.PermissionError)
    existing = frappe.db.get_value("Field Route Visit Log", filters, fields,
                                   as_dict=True, for_update=True)
    if existing:
        return acknowledgement(existing)
    if plan.status != "Published":
        frappe.throw("Route is no longer published")
    stop = next((s for s in plan.stops if s.name == payload.get("stop")), None)
    if not stop:
        frappe.throw("The stop is not on the assigned route")
    if not _can_read_route_stop(stop):
        # Reject this record without treating it as an expired user session.
        frappe.throw("Access to the stop's Customer or Address has changed")
    if stop.status != "Pending":
        frappe.throw("This stop is already resolved. Ask your manager to reopen it.")
    log = frappe.get_doc({
        "doctype": "Field Route Visit Log", "route_plan": plan.name,
        "stop_id": stop.name, "outlet": stop.outlet,
        "customer": stop.customer, "address": stop.address,
        "salesperson": frappe.session.user, "outcome": outcome,
        "reason": reason, "action_taken": action, "next_action": next_action,
        "next_action_date": next_date, "postponed_to": postponed,
        "recorded_at": when, "latitude": lat, "longitude": lon,
        "accuracy": accuracy, "operation_id": uid, "payload_hash": digest,
    })
    # Agent cannot mutate manager-owned route documents directly; route API enforces ownership.
    log.insert(ignore_permissions=True)
    stop.status = outcome
    stop.status_reason = reason
    stop.action_taken = action
    stop.next_action = next_action
    stop.next_action_date = next_date
    stop.postponed_to = postponed
    stop.visited_at = when if outcome == "Done" else None
    stop.latitude, stop.longitude, stop.accuracy = lat, lon, accuracy
    plan.save(ignore_permissions=True)
    return {"id": uid, "name": log.name, "doctype": "Field Route Visit Log", "duplicate": False}
