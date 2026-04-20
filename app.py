from flask import Flask, request, jsonify, send_from_directory
import statistics, csv, json, io, os

app = Flask(__name__)

def calc_stats(values):
    n = len(values)
    if n == 0:
        raise ValueError("No numeric values found")
    return {
        "count": n,
        "sum": round(sum(values), 4),
        "mean": round(statistics.mean(values), 4),
        "median": round(statistics.median(values), 4),
        "min": round(min(values), 4),
        "max": round(max(values), 4),
        "stdev": round(statistics.stdev(values), 4) if n > 1 else 0,
    }

def parse_file(content, filename):
    ext = os.path.splitext(filename)[1].lower()
    results = {}

    if ext == ".json":
        data = json.loads(content)
        if isinstance(data, list) and data and isinstance(data[0], dict):
            for key in data[0]:
                vals = []
                for row in data:
                    try:
                        vals.append(float(row[key]))
                    except (ValueError, TypeError, KeyError):
                        pass
                if vals:
                    results[key] = calc_stats(vals)
        elif isinstance(data, dict):
            for key, val in data.items():
                if isinstance(val, list):
                    vals = []
                    for v in val:
                        try:
                            vals.append(float(v))
                        except (ValueError, TypeError):
                            pass
                    if vals:
                        results[key] = calc_stats(vals)
        if not results:
            raise ValueError("Cannot extract numeric columns from JSON")

    elif ext == ".csv":
        reader = csv.DictReader(io.StringIO(content))
        columns = {}
        for row in reader:
            for key, val in row.items():
                try:
                    columns.setdefault(key, []).append(float(val))
                except (ValueError, TypeError):
                    pass
        if not columns:
            raise ValueError("No numeric columns found in CSV")
        for key, vals in columns.items():
            results[key] = calc_stats(vals)

    else:
        # plain numbers, one per line
        vals = []
        for line in content.splitlines():
            line = line.strip().replace(",", ".")
            try:
                vals.append(float(line))
            except ValueError:
                pass
        if not vals:
            raise ValueError("No numeric values found in file")
        results["values"] = calc_stats(vals)

    return results

@app.route("/")
def index():
    return send_from_directory(".", "index.html")

@app.route("/calculate", methods=["POST"])
def calculate():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400
    f = request.files["file"]
    if f.filename == "":
        return jsonify({"error": "Empty filename"}), 400
    try:
        content = f.read().decode("utf-8")
        results = parse_file(content, f.filename)
        return jsonify({"ok": True, "results": results})
    except ZeroDivisionError:
        return jsonify({"error": "Division by zero"}), 400
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Processing error: {e}"}), 500

if __name__ == "__main__":
    app.run(debug=True)
