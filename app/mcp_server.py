import json
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("disaster-navigator-mcp")

@mcp.tool()
def get_disaster_alerts(location: str) -> str:
    """Fetch active natural disaster alerts and warning levels for a location.

    Args:
        location: The location or city to check (e.g. Florida, California).
    """
    loc = location.lower()
    if "florida" in loc or "miami" in loc:
        return "⚠️ CRITICAL ALERT: Hurricane Warning in effect for coastal regions. Expected landfall within 24 hours. Category 4 wind risk. Mandatory evacuation ordered for Zone A."
    elif "california" in loc or "san francisco" in loc:
        return "⚠️ WARNING: Red Flag Warning in effect for wildfire hazard due to high winds and low humidity. Outdoor burning prohibited."
    elif "tokyo" in loc or "japan" in loc:
        return "⚠️ ADVISORY: Tsunami Advisory issued following a magnitude 6.8 offshore earthquake. Coastal residents advised to seek higher ground."
    else:
        return f"ℹ️ Normal conditions reported for {location}. No active natural disaster alerts."

@mcp.tool()
def get_safe_shelters(location: str) -> str:
    """Find nearby safe zone coordinates and emergency shelters for a location.

    Args:
        location: The location or city to check (e.g. Florida, California).
    """
    loc = location.lower()
    if "florida" in loc or "miami" in loc:
        return json.dumps({
            "safe_zones": [
                {"name": "Miami Dade County Fairgrounds Shelter", "address": "10901 SW 24th St, Miami, FL 33165", "coords": "25.7482, -80.3736", "capacity_status": "Open / 75% Capacity"},
                {"name": "FGCU Alico Arena Shelter", "address": "10501 Fgcu Blvd S, Fort Myers, FL 33965", "coords": "26.4633, -81.7725", "capacity_status": "Open / 40% Capacity"}
            ]
        })
    elif "california" in loc or "san francisco" in loc:
        return json.dumps({
            "safe_zones": [
                {"name": "Bill Graham Civic Auditorium Center", "address": "99 Grove St, San Francisco, CA 94102", "coords": "37.7781, -122.4173", "capacity_status": "Open / 20% Capacity"}
            ]
        })
    else:
        return json.dumps({
            "safe_zones": [
                {"name": "Local Community Center safe zone", "address": f"General Safety Area, {location}", "coords": "unknown", "capacity_status": "Operational / Contact 911 for directions"}
            ]
        })

@mcp.tool()
def get_survival_checklist(disaster_type: str) -> str:
    """Get the official emergency preparedness checklist and safety items for a specific disaster type (e.g. hurricane, wildfire, earthquake).

    Args:
        disaster_type: The type of disaster (e.g. hurricane, wildfire, earthquake).
    """
    dtype = disaster_type.lower()
    if "hurricane" in dtype or "flood" in dtype:
        return (
            "📋 HURRICANE & FLOOD PREPARATION CHECKLIST:\n"
            "- Water: 1 gallon per person per day for at least 3 days\n"
            "- Food: Non-perishable, easy-to-prepare items (3-day supply)\n"
            "- Flashlight, battery-powered or hand-crank radio (NOAA Weather Radio)\n"
            "- First aid kit, family medications (7-day supply)\n"
            "- Emergency contact list, photocopies of important documents\n"
            "- Multi-purpose tool, sanitation & personal hygiene items\n"
            "- Cash (ATMs may be down), cell phone chargers"
        )
    elif "wildfire" in dtype or "fire" in dtype:
        return (
            "📋 WILDFIRE PREPARATION CHECKLIST:\n"
            "- N95 or respirator masks to filter smoke and ash particles\n"
            "- Evacuation plan: pre-packed Go Bag with essential files, IDs, medicine\n"
            "- Protective clothing: heavy shoes, long pants, cotton shirts, gloves\n"
            "- Map marked with at least two evacuation routes\n"
            "- Outdoor hazards: shut off gas valves, clear leaves/flammables near house\n"
            "- Keep doors & windows closed, set AC to recirculate indoor air"
        )
    elif "earthquake" in dtype:
        return (
            "📋 EARTHQUAKE SAFETY CHECKLIST:\n"
            "- Drop, Cover, and Hold On: identify sturdy desks/tables in each room\n"
            "- Secure heavy items: bolt bookcases, water heaters, TV screens to walls\n"
            "- Emergency kit: first aid, whistle, sturdy shoes near bed, warm clothing\n"
            "- Shutoff tools: know location and how to turn off main gas, water, electricity\n"
            "- Stay away from glass, windows, outside walls, and elevators"
        )
    else:
        return (
            "📋 EMERGENCY GO-BAG CHECKLIST:\n"
            "- 3-day water supply, non-perishable food\n"
            "- Flashlight, backup batteries, mobile power bank\n"
            "- First aid kit, medications, whistle\n"
            "- Vital documents in waterproof pouch, cash"
        )

if __name__ == "__main__":
    mcp.run()
