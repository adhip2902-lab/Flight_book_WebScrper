from flask import Flask, render_template, request, jsonify
import requests
import subprocess
import json

app = Flask(__name__)

API_KEY = "a91ce8cc963cb52d56d6b40ca662cc81"
BASE_URL = "http://api.aviationstack.com/v1/flights"

# ----------------------------
# Route: Homepage
# ----------------------------
@app.route("/")
def home():
    # Load airport codes for dropdown
    with open("C:/Users/rajib/projects/agents/project_ai/Flight_book_WebScrper/static/airports.json", "r") as f:
        airports = json.load(f)
    return render_template("index.html", airports=airports)

# ----------------------------
# Route: Fetch Flights
# ----------------------------
@app.route("/search", methods=["POST"])
def search_flights():
    dep_iata = request.form.get("dep_iata")
    arr_iata = request.form.get("arr_iata")

    params = {
        "access_key": API_KEY,
        "dep_iata": dep_iata,
        "arr_iata": arr_iata,
    }

    response = requests.get(BASE_URL, params=params)
    data = response.json()

    if "data" not in data or len(data["data"]) == 0:
        return jsonify({"flights": [], "message": "No flights found."})

    flights = []
    for f in data["data"]:
        flights.append({
            "airline": f["airline"]["name"] if f["airline"] else "N/A",
            "flight_number": f["flight"]["iata"] if f["flight"] else "N/A",
            "from": f["departure"]["airport"],
            "to": f["arrival"]["airport"],
            "dep_time": f["departure"]["scheduled"],
            "arr_time": f["arrival"]["scheduled"],
            "status": f.get("flight_status", "Unknown")
        })

    # Send to local Llama 3.2 via Ollama
    best_flights = get_best_flights_from_ollama(flights)

    return jsonify({
        "flights": flights,
        "best_flights": best_flights,
        "message": f"Found {len(flights)} flights."
    })

# ----------------------------
# Function: Send to Ollama (Llama 3.2)
# ----------------------------
def get_best_flights_from_ollama(flights):
    """Ask local Ollama Llama 3.2 to choose the 3 best flights."""
    try:
        prompt = (
            "Here is a list of flights (in JSON). "
            "Pick the 3 best flights based on airline reputation, on-time schedule, "
            "and earliest arrival. Return only JSON with key 'best_flights'.\n\n"
            f"{json.dumps(flights, indent=2)}"
        )

        # Run Ollama model locally
        result = subprocess.run(
            ["ollama", "run", "llama3.2", prompt],
            capture_output=True,
            text=True,
            timeout=60
        )

        output = result.stdout.strip()

        # Try to extract JSON part
        try:
            parsed = json.loads(output)
            if "best_flights" in parsed:
                return parsed["best_flights"]
        except Exception:
            pass

        # Fallback: return top 3 flights if model response not JSON
        return flights[:3]
    except Exception as e:
        print("Error with Ollama:", e)
        return flights[:3]


if __name__ == "__main__":
    app.run(debug=True)
