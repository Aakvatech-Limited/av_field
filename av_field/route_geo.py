"""Pure GeoJSON point selection and Geoapify response validation."""
import json
import math


class RoutingError(ValueError):
    pass


def point_from_geojson(value):
    """Return [longitude, latitude] for exactly one unambiguous Point feature.

    GeoJSON uses lon/lat, unlike Leaflet's LatLng UI array. We deliberately
    reject ambiguous multi-point geometries rather than route to the wrong site.
    """
    try:
        data = json.loads(value) if isinstance(value, str) else value
        if not isinstance(data, dict) or data.get("type") != "FeatureCollection":
            raise RoutingError("Geolocation must contain a GeoJSON FeatureCollection")
        features = data.get("features")
        if not isinstance(features, list):
            raise RoutingError("Geolocation features are invalid")
        points = [f["geometry"]["coordinates"] for f in features
                  if isinstance(f, dict) and isinstance(f.get("geometry"), dict)
                  and f["geometry"].get("type") == "Point"]
        if len(points) != 1 or len(features) != 1:
            raise RoutingError("Select exactly one point marker on the Address")
        coords = points[0]
        if not isinstance(coords, list) or len(coords) < 2:
            raise RoutingError("Point coordinates are invalid")
        lon, lat = coords[:2]
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
               for v in (lon, lat)):
            raise RoutingError("Point coordinates must be finite numbers")
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            raise RoutingError("Point coordinates are outside valid ranges")
        return [float(lon), float(lat)]
    except (TypeError, KeyError, IndexError, json.JSONDecodeError) as exc:
        raise RoutingError("Address Geolocation contains invalid GeoJSON") from exc


def optimized_jobs(result, expected_ids):
    """Extract job sequence and estimated arrival seconds; refuse partial answers."""
    if not isinstance(result, dict) or result.get("type") != "FeatureCollection":
        raise RoutingError("Invalid Geoapify route response")
    properties = result.get("properties") or {}
    issues = properties.get("issues") if isinstance(properties, dict) else None
    if issues and not isinstance(issues, dict):
        raise RoutingError("Invalid Geoapify routing issues")
    if issues and any(value for key, value in issues.items() if key.lower().startswith("unassigned")):
        raise RoutingError("Geoapify could not schedule all requested visits")
    features = result.get("features")
    if not isinstance(features, list) or len(features) != 1 or not isinstance(features[0], dict):
        raise RoutingError("Expected one Geoapify agent route")
    props = features[0].get("properties")
    actions = props.get("actions") if isinstance(props, dict) else None
    if not isinstance(actions, list):
        raise RoutingError("Invalid Geoapify route actions")
    expected = set(expected_ids)
    seen = set()
    sequence = []
    for action in actions:
        if not isinstance(action, dict):
            raise RoutingError("Invalid Geoapify route action")
        job_id, index = action.get("job_id"), action.get("job_index")
        if job_id is None and index is None:
            continue
        if index is not None:
            if type(index) is not int or not 0 <= index < len(expected_ids):
                raise RoutingError("Geoapify returned an unexpected job index")
            if job_id is not None and job_id != expected_ids[index]:
                raise RoutingError("Geoapify returned conflicting job references")
            job_id = expected_ids[index]
        if not isinstance(job_id, str) or job_id not in expected or job_id in seen:
            raise RoutingError("Geoapify returned an unexpected or duplicate job")
        arrival = action.get("start_time")
        if arrival is not None and (
            type(arrival) not in (int, float) or not 0 <= arrival < 86400
        ):
            raise RoutingError("Geoapify returned an invalid arrival time")
        seen.add(job_id)
        sequence.append({"id": job_id, "arrival_seconds": arrival})
    if seen != expected:
        raise RoutingError("Geoapify returned a partial route")
    distance, travel_time = props.get("distance"), props.get("time")
    if any(type(value) not in (int, float) or not 0 <= value < math.inf
           for value in (distance, travel_time)):
        raise RoutingError("Geoapify did not provide valid route totals")
    return sequence, float(distance), float(travel_time)
