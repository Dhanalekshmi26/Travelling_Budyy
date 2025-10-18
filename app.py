import numpy as np
from flask import Flask, render_template, request

app = Flask(__name__)

def travelling_buddy(budget_input, duration, travelers, travel_style, destination_preference, starting_city):
    result = {"error": None, "plan": None}
    
    # Process budget
    try:
        if budget_input.upper().endswith('USD'):
            budget_usd = float(budget_input.replace('USD', '').strip())
            budget = budget_usd * 84  # Approx USD to INR (Oct 2025)
            result["budget_converted"] = f"Converted to INR: ₹{budget:.2f}"
        else:
            budget = float(budget_input)
        
        if budget < 1000:
            result["error"] = "Sorry, your budget must be ₹1000 or higher for a feasible trip, including round-trip travel."
            return result
        
        duration = int(duration)
        travelers = int(travelers)
        travel_style = travel_style.lower()
        destination_preference = destination_preference.lower()
        starting_city = starting_city.lower()
    except ValueError:
        result["error"] = "Invalid input. Please enter numbers where required."
        return result
    
    if duration <= 0 or travelers <= 0:
        result["error"] = "Inputs must be positive. Try again."
        return result
    
    # Limit travelers for low budgets
    if budget / travelers < 1000 and travelers > 1:
        result["warning"] = f"₹{budget} is tight for {travelers} people. Planning for 1 person."
        travelers = 1
    
    # Cost factor
    cost_factor = 0.8 if travel_style in ["budget", "backpacker"] else 1.2 if travel_style == "comfort" else 1.0
    
    # Cost estimates
    base_costs = {
        "beach": {"stay": 600, "food": 300, "local_transport": 200, "activities": 200},
        "mountain": {"stay": 700, "food": 350, "local_transport": 250, "activities": 250},
        "city": {"stay": 800, "food": 400, "local_transport": 150, "activities": 300}
    }
    
    # Destination details
    destination_details = {
        "beach": [
            {"place": "Pondicherry", "hotels": "Le Pondy or budget guesthouses (₹600-1000/night)", 
             "round_trip_transport": {
                 "chennai": {"desc": "Bus (₹400-500 round-trip)", "cost": 450},
                 "pune": {"desc": "Flight to Chennai (₹6000-8000 round-trip) then bus (₹500)", "cost": 6500},
                 "ahmedabad": {"desc": "Flight to Chennai (₹7000-10000 round-trip) then bus (₹500)", "cost": 7500},
                 "bangalore": {"desc": "Bus (₹600-800 round-trip)", "cost": 700},
                 "delhi": {"desc": "Flight to Chennai (₹8000-11000 round-trip) then bus (₹500)", "cost": 8500},
                 "amritsar": {"desc": "Flight to Chennai (₹9000-12000 round-trip) then bus (₹500)", "cost": 9500},
                 "kochi": {"desc": "Flight to Chennai (₹6000-9000 round-trip) then bus (₹500)", "cost": 6500},
                 "kolkata": {"desc": "Flight to Chennai (₹7000-10000 round-trip) then bus (₹500)", "cost": 7500},
                 "goa": {"desc": "Flight to Chennai (₹7000-10000 round-trip) then bus (₹500)", "cost": 7500}
             }, "best_time": "Oct-Mar"},
            {"place": "Varkala, Kerala", "hotels": "Zostel Varkala or homestays (₹500-800/night)", 
             "round_trip_transport": {
                 "chennai": {"desc": "Train to Trivandrum (₹1000-1600 round-trip) then bus (₹200)", "cost": 1200},
                 "pune": {"desc": "Flight to Trivandrum (₹8000-12000 round-trip)", "cost": 10000},
                 "ahmedabad": {"desc": "Flight to Trivandrum (₹8000-12000 round-trip)", "cost": 10000},
                 "bangalore": {"desc": "Train to Trivandrum (₹800-1200 round-trip)", "cost": 1000},
                 "delhi": {"desc": "Flight to Trivandrum (₹8000-11000 round-trip)", "cost": 9500},
                 "amritsar": {"desc": "Flight to Trivandrum (₹9000-13000 round-trip)", "cost": 11000},
                 "kochi": {"desc": "Bus to Trivandrum (₹400-600 round-trip)", "cost": 500},
                 "kolkata": {"desc": "Flight to Trivandrum (₹7000-10000 round-trip)", "cost": 8500},
                 "goa": {"desc": "Flight to Trivandrum (₹6000-9000 round-trip)", "cost": 7500}
             }, "best_time": "Oct-Mar"}
        ],
        "mountain": [
            {"place": "Kasauli, Himachal Pradesh", "hotels": "Budget guesthouses or homestays (₹500-800/night)", 
             "round_trip_transport": {
                 "dehradun": {"desc": "Bus to Chandigarh (₹600-1000 round-trip) then taxi (₹1000)", "cost": 1600},
                 "jaipur": {"desc": "Train to Chandigarh (₹1600-2400 round-trip) then taxi (₹1000)", "cost": 2600},
                 "pune": {"desc": "Flight to Chandigarh (₹8000-12000 round-trip) then taxi (₹1000)", "cost": 9000},
                 "bangalore": {"desc": "Flight to Chandigarh (₹8000-11000 round-trip) then taxi (₹1000)", "cost": 9000},
                 "delhi": {"desc": "Bus to Chandigarh (₹800-1200 round-trip) then taxi (₹1000)", "cost": 2000},
                 "amritsar": {"desc": "Train to Chandigarh (₹600-1000 round-trip) then taxi (₹1000)", "cost": 1600},
                 "kochi": {"desc": "Flight to Chandigarh (₹9000-13000 round-trip) then taxi (₹1000)", "cost": 10000},
                 "kolkata": {"desc": "Flight to Chandigarh (₹8000-11000 round-trip) then taxi (₹1000)", "cost": 9000},
                 "goa": {"desc": "Flight to Chandigarh (₹8000-12000 round-trip) then taxi (₹1000)", "cost": 9000}
             }, "best_time": "Mar-Jun, Sep-Nov"},
            {"place": "Mount Abu, Rajasthan", "hotels": "Hotel Hilltone or budget stays (₹600-900/night)", 
             "round_trip_transport": {
                 "ahmedabad": {"desc": "Bus (₹600-1000 round-trip)", "cost": 800},
                 "jaipur": {"desc": "Train (₹1000-1600 round-trip)", "cost": 1300},
                 "pune": {"desc": "Train to Abu Road (₹1200-2000 round-trip)", "cost": 1600},
                 "bangalore": {"desc": "Flight to Udaipur (₹7000-10000 round-trip) then bus (₹500)", "cost": 7500},
                 "delhi": {"desc": "Train to Abu Road (₹1200-1800 round-trip)", "cost": 1500},
                 "amritsar": {"desc": "Flight to Udaipur (₹8000-11000 round-trip) then bus (₹500)", "cost": 8500},
                 "kochi": {"desc": "Flight to Udaipur (₹8000-12000 round-trip) then bus (₹500)", "cost": 8500},
                 "kolkata": {"desc": "Flight to Udaipur (₹7000-10000 round-trip) then bus (₹500)", "cost": 7500},
                 "goa": {"desc": "Flight to Udaipur (₹6000-9000 round-trip) then bus (₹500)", "cost": 6500}
             }, "best_time": "Oct-Mar"}
        ],
        "city": [
            {"place": "Pushkar, Rajasthan", "hotels": "Zostel Pushkar or guesthouses (₹500-800/night)", 
             "round_trip_transport": {
                 "jaipur": {"desc": "Bus (₹400-600 round-trip)", "cost": 500},
                 "dehradun": {"desc": "Train to Ajmer (₹1600-2400 round-trip) then bus (₹100)", "cost": 1700},
                 "pune": {"desc": "Flight to Jaipur (₹8000-12000 round-trip) then bus (₹600)", "cost": 8600},
                 "bangalore": {"desc": "Flight to Jaipur (₹7000-10000 round-trip) then bus (₹600)", "cost": 7600},
                 "delhi": {"desc": "Bus to Ajmer (₹800-1200 round-trip) then bus (₹100)", "cost": 900},
                 "amritsar": {"desc": "Train to Ajmer (₹1600-2400 round-trip) then bus (₹100)", "cost": 1700},
                 "kochi": {"desc": "Flight to Jaipur (₹8000-12000 round-trip) then bus (₹600)", "cost": 8600},
                 "kolkata": {"desc": "Flight to Jaipur (₹7000-10000 round-trip) then bus (₹600)", "cost": 7600},
                 "goa": {"desc": "Flight to Jaipur (₹6000-9000 round-trip) then bus (₹600)", "cost": 6600}
             }, "best_time": "Oct-Mar"},
            {"place": "Rishikesh, Uttarakhand", "hotels": "Swiss Cottage or yoga retreats (₹500-900/night)", 
             "round_trip_transport": {
                 "dehradun": {"desc": "Bus or taxi (₹400-800 round-trip)", "cost": 600},
                 "jaipur": {"desc": "Train (₹1200-2000 round-trip)", "cost": 1600},
                 "chennai": {"desc": "Flight to Dehradun (₹8000-12000 round-trip)", "cost": 10000},
                 "bangalore": {"desc": "Flight to Dehradun (₹7000-10000 round-trip)", "cost": 8500},
                 "delhi": {"desc": "Bus (₹600-1000 round-trip)", "cost": 800},
                 "amritsar": {"desc": "Train to Dehradun (₹1200-1800 round-trip)", "cost": 1500},
                 "kochi": {"desc": "Flight to Dehradun (₹8000-12000 round-trip)", "cost": 10000},
                 "kolkata": {"desc": "Flight to Dehradun (₹7000-10000 round-trip)", "cost": 8500},
                 "goa": {"desc": "Flight to Dehradun (₹6000-9000 round-trip)", "cost": 7500}
             }, "best_time": "Sep-Jun"}
        ],
        "day_trip": [
            {"place": "Sinhagad Fort from Pune", "type": "mountain", 
             "round_trip_transport": {"pune": {"desc": "Bus or shared taxi (₹100-200 round-trip)", "cost": 150}},
             "hotels": "No stay (day trip)", "food": "Street food or dhabas (₹100-150)", "food_cost": 125,
             "activities": "Fort trek, nature views (free)", "activity_cost": 0, "best_time": "Oct-Mar"},
            {"place": "Mahabalipuram from Chennai", "type": "beach", 
             "round_trip_transport": {"chennai": {"desc": "Bus (₹100-150 round-trip)", "cost": 125}},
             "hotels": "No stay (day trip)", "food": "Local seafood or stalls (₹100-150)", "food_cost": 125,
             "activities": "Shore Temple visit, beach walk (₹30 entry)", "activity_cost": 30, "best_time": "Oct-Mar"},
            {"place": "Sabarmati Riverfront from Ahmedabad", "type": "city", 
             "round_trip_transport": {"ahmedabad": {"desc": "Auto or bus (₹50-100 round-trip)", "cost": 75}},
             "hotels": "No stay (day trip)", "food": "Street food (₹100-150)", "food_cost": 125,
             "activities": "Riverfront walk, Gandhi Ashram (free)", "activity_cost": 0, "best_time": "Oct-Mar"},
            {"place": "Brahmatal Lake from Dehradun", "type": "mountain", 
             "round_trip_transport": {"dehradun": {"desc": "Bus to Haridwar (₹100-200 round-trip)", "cost": 150}},
             "hotels": "No stay (day trip)", "food": "Local dhabas (₹100-150)", "food_cost": 125,
             "activities": "Lake walk, meditation (free)", "activity_cost": 0, "best_time": "Sep-Mar"},
            {"place": "Chomu Fort from Jaipur", "type": "city", 
             "round_trip_transport": {"jaipur": {"desc": "Bus (₹100-150 round-trip)", "cost": 125}},
             "hotels": "No stay (day trip)", "food": "Street food or dhabas (₹100-150)", "food_cost": 125,
             "activities": "Fort visit, local exploration (₹50 entry)", "activity_cost": 50, "best_time": "Oct-Mar"},
            {"place": "Mysore Palace from Bangalore", "type": "city", 
             "round_trip_transport": {"bangalore": {"desc": "Bus (₹200-300 round-trip)", "cost": 250}},
             "hotels": "No stay (day trip)", "food": "Street food or dhabas (₹100-150)", "food_cost": 125,
             "activities": "Palace visit, local markets (₹50 entry)", "activity_cost": 50, "best_time": "Oct-Mar"},
            {"place": "Sikandra from Delhi", "type": "city", 
             "round_trip_transport": {"delhi": {"desc": "Bus to Agra (₹400-600 round-trip)", "cost": 500}},
             "hotels": "No stay (day trip)", "food": "Street food or dhabas (₹100-150)", "food_cost": 125,
             "activities": "Tomb visit, local exploration (free)", "activity_cost": 0, "best_time": "Oct-Mar"},
            {"place": "Wagah Border from Amritsar", "type": "city", 
             "round_trip_transport": {"amritsar": {"desc": "Auto or taxi (₹200-300 round-trip)", "cost": 250}},
             "hotels": "No stay (day trip)", "food": "Street food (₹100-150)", "food_cost": 125,
             "activities": "Border ceremony, local exploration (free)", "activity_cost": 0, "best_time": "Oct-Mar"},
            {"place": "Alleppey Backwaters from Kochi", "type": "beach", 
             "round_trip_transport": {"kochi": {"desc": "Bus (₹200-300 round-trip)", "cost": 250}},
             "hotels": "No stay (day trip)", "food": "Local seafood (₹100-150)", "food_cost": 125,
             "activities": "Backwater boat ride, village walk (₹100)", "activity_cost": 100, "best_time": "Oct-Mar"},
            {"place": "Sundarbans from Kolkata", "type": "beach", 
             "round_trip_transport": {"kolkata": {"desc": "Bus to Basanti (₹200-300 round-trip) then ferry (₹100)", "cost": 350}},
             "hotels": "No stay (day trip)", "food": "Local food stalls (₹100-150)", "food_cost": 125,
             "activities": "Mangrove boat tour (₹200)", "activity_cost": 200, "best_time": "Oct-Mar"},
            {"place": "Baga Beach from Goa", "type": "beach", 
             "round_trip_transport": {"goa": {"desc": "Auto or taxi (₹100-200 round-trip)", "cost": 150}},
             "hotels": "No stay (day trip)", "food": "Beach shacks (₹100-150)", "food_cost": 125,
             "activities": "Beach walk, water sports (₹200)", "activity_cost": 200, "best_time": "Oct-Mar"}
        ]
    }
    
    # Filter starting cities
    allowed_cities = ["pune", "chennai", "jaipur", "dehradun", "ahmedabad", "bangalore", "delhi", "amritsar", "kochi", "kolkata", "goa"]
    if starting_city not in allowed_cities:
        result["error"] = f"Sorry, {starting_city.capitalize()} is not supported for low-budget trips. Try Pune, Chennai, Jaipur, Dehradun, Ahmedabad, Bangalore, Delhi, Amritsar, Kochi, Kolkata, or Goa."
        return result
    
    # Suggest destination type
    total_daily_budget_pp = budget / (duration * travelers)
    suggested_type = destination_preference if destination_preference != "any" else None
    
    if not suggested_type:
        if total_daily_budget_pp < 1500:
            suggested_type = "day_trip"
            result["suggestion"] = "Based on your budget, a relaxing day trip is recommended for affordability."
        elif total_daily_budget_pp < 2000:
            suggested_type = "beach"
            result["suggestion"] = "A beach destination is great for relaxation on your budget."
        elif total_daily_budget_pp < 3000:
            suggested_type = "mountain"
            result["suggestion"] = "A mountain getaway offers peace within your budget."
        else:
            suggested_type = "city"
            result["suggestion"] = "A city trip provides variety and comfort for your budget."
    
    # Select destination
    if suggested_type == "day_trip":
        destinations = [d for d in destination_details["day_trip"] if starting_city in d["round_trip_transport"]]
        if not destinations:
            result["error"] = f"No day trips available from {starting_city.capitalize()} within ₹{budget}. Try a different city or increase budget."
            return result
        selected_destination = destinations[0]
        duration = 1  # Day trip
        costs = {"stay": 0, "food": selected_destination["food_cost"], 
                 "local_transport": selected_destination["round_trip_transport"][starting_city]["cost"], 
                 "activities": selected_destination["activity_cost"]}
    else:
        if suggested_type not in base_costs:
            result["error"] = "Invalid destination type. Try beach, mountain, city, or 'any'."
            return result
        destinations = destination_details[suggested_type]
        selected_destination = destinations[0]
        if starting_city in ["chennai", "pune", "bangalore", "kochi", "goa"] and suggested_type in ["beach", "mountain"]:
            selected_destination = destinations[1] if len(destinations) > 1 else destinations[0]
        costs = base_costs[suggested_type]
    
    # Calculate daily costs
    daily_stay = costs["stay"] * cost_factor
    daily_food = costs["food"] * cost_factor
    daily_local_transport = costs["local_transport"] * cost_factor
    daily_activities = costs["activities"] * cost_factor
    daily_total_pp = daily_stay + daily_food + daily_local_transport + daily_activities
    
    # Get round-trip transport cost
    transport_cost_pp = selected_destination["round_trip_transport"][starting_city]["cost"] if starting_city in selected_destination["round_trip_transport"] else list(selected_destination["round_trip_transport"].values())[0]["cost"]
    transport_desc = selected_destination["round_trip_transport"][starting_city]["desc"] if starting_city in selected_destination["round_trip_transport"] else list(selected_destination["round_trip_transport"].values())[0]["desc"]
    
    # Total cost
    total_cost = (daily_total_pp * duration * travelers) + (transport_cost_pp * travelers)
    
    # Check budget
    buffer = total_cost * 0.1
    if total_cost + buffer > budget:
        suggested_duration = max(1, int((budget - transport_cost_pp * travelers) / (daily_total_pp * travelers * 1.1)))
        result["error"] = f"Oops! ₹{budget:.2f} is too low for a {duration}-day trip to {selected_destination['place']} for {travelers} people, including round-trip travel. Suggested duration: {suggested_duration} days, or increase budget to ₹{(total_cost + buffer):.2f}."
        return result
    
    # Allocate budget
    budget_breakdown = np.array([daily_stay, daily_food, daily_local_transport, daily_activities]) / daily_total_pp * ((budget - transport_cost_pp * travelers) / travelers / duration) if daily_total_pp > 0 else np.array([0, costs["food"], costs["local_transport"], costs["activities"]])
    
    # Generate plan
    plan = {
        "place": selected_destination["place"],
        "type": selected_destination.get("type", suggested_type).capitalize(),
        "duration": duration,
        "travelers": travelers,
        "best_time": selected_destination["best_time"],
        "hotels": selected_destination["hotels"],
        "transport": f"From {starting_city.capitalize()}: {transport_desc} (₹{transport_cost_pp:.2f} per person)",
        "total_cost": f"₹{total_cost:.2f} (within ₹{budget:.2f}, with ₹{budget - total_cost - buffer:.2f} left)",
        "breakdown": [
            f"Stay: ₹{budget_breakdown[0]:.2f}" if daily_stay > 0 else "Stay: ₹0 (day trip)",
            f"Food: ₹{budget_breakdown[1]:.2f}",
            f"Local Transport: ₹{budget_breakdown[2]:.2f}",
            f"Activities: ₹{budget_breakdown[3]:.2f}"
        ]
    }
    
    # Itinerary
    activities = {
        "beach": ["Arrival, check-in, beach walk with sunset yoga.", "Swim, local seafood, relax on beach.", "Visit nearby temples/markets, evening beach chill."],
        "mountain": ["Arrival, settle in, short nature walk.", "Gentle hike, tea tasting, meditation.", "Visit monastery/viewpoint, restful afternoon."],
        "city": ["Arrival, lakeside stroll, local cuisine.", "Yoga or temple visit, downtime by water.", "Cultural exploration, shopping, evening unwind."],
        "day_trip": [f"Start early, {selected_destination['activities']}, enjoy {selected_destination['food']}, return to {starting_city.capitalize()}."]
    }
    plan["itinerary"] = activities[suggested_type][:duration]
    plan["tips"] = "Book via IRCTC/RedBus for transport, Booking.com for stays. Eat street food for savings. Verify costs as prices may vary."
    
    result["plan"] = plan
    return result

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        # Get form data
        budget_input = request.form["budget"]
        duration = request.form["duration"]
        travelers = request.form["travelers"]
        travel_style = request.form["travel_style"]
        destination_preference = request.form["destination_preference"]
        starting_city = request.form["starting_city"]
        
        # Process with travelling_buddy
        result = travelling_buddy(budget_input, duration, travelers, travel_style, destination_preference, starting_city)
        
        return render_template("webpage.html", result=result)
    
    return render_template("webpage.html", result={})

if __name__ == "__main__":
    import webbrowser
    webbrowser.open("http://127.0.0.1:5000")
    app.run(debug=True)