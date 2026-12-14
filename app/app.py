import math
import os
import time
from flask import Flask, jsonify

app = Flask(__name__)


@app.route("/")
def index():
    pod_name = os.getenv("POD_NAME", "local-pod")
    node_name = os.getenv("NODE_NAME", "local-node")
    db_name = os.getenv("dbname", "not-configured")
    db_user = os.getenv("username", "not-configured")
    secret_loaded = bool(os.getenv("password"))

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>EKS Enterprise Platform</title>
        <style>
            body {{ font-family: Arial, sans-serif; background: #0f172a; color: #e2e8f0; padding: 40px; }}
            .card {{ background: #1e293b; border-radius: 12px; padding: 24px; max-width: 720px; margin: auto; box-shadow: 0 8px 24px rgba(0,0,0,0.4); }}
            h1 {{ color: #38bdf8; margin-top: 0; }}
            .badge {{ display: inline-block; padding: 4px 10px; border-radius: 6px; background: #16a34a; color: white; font-size: 13px; }}
            table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
            td {{ padding: 10px; border-bottom: 1px solid #334155; }}
            td:first-child {{ color: #94a3b8; width: 42%; }}
            code {{ background: #0f172a; padding: 3px 6px; border-radius: 4px; color: #38bdf8; }}
        </style>
    </head>
    <body>
        <div class="card">
            <h1>Amazon EKS Production Platform</h1>
            <span class="badge">Healthy &amp; Running</span>
            <table>
                <tr><td>Pod Name</td><td><code>{pod_name}</code></td></tr>
                <tr><td>Worker Node</td><td><code>{node_name}</code></td></tr>
                <tr><td>Database Name (Secrets Manager)</td><td><code>{db_name}</code></td></tr>
                <tr><td>Database User (Secrets Manager)</td><td><code>{db_user}</code></td></tr>
                <tr><td>DB Secret Injected via KMS/ESO</td><td><code>{"Yes (Masked)" if secret_loaded else "No"}</code></td></tr>
            </table>
        </div>
    </body>
    </html>
    """


@app.route("/healthz")
def healthz():
    return jsonify({"status": "ok"}), 200


@app.route("/load")
def cpu_load():
    end = time.time() + 1.5
    x = 0.0
    while time.time() < end:
        x += math.sqrt(12345.6789)
    return jsonify({"status": "cpu_load_generated", "result": round(x, 2)}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
