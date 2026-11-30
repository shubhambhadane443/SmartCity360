import os
import csv
import io
import sqlite3
from datetime import date, timedelta

from flask import (
    Flask, render_template, request, redirect,
    url_for, jsonify, Response, flash
)

from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet


app = Flask(__name__)
app.secret_key = "smartcity360_project_key"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "smartcity.db")


# ==========================================
# MODULE CONFIGURATION
# ==========================================

MODULES = {
    "traffic": {
        "table": "traffic_data",
        "title": "Traffic",
        "fields": [
            ("record_date", "Date", "date"),
            ("vehicle_count", "Vehicle Count", "number"),
            ("accident_count", "Accident Count", "number")
        ],
        "columns": [
            "id", "area_name", "record_date",
            "vehicle_count", "accident_count"
        ]
    },

    "pollution": {
        "table": "pollution_data",
        "title": "Pollution",
        "fields": [
            ("record_date", "Date", "date"),
            ("aqi", "AQI", "number"),
            ("pm25", "PM2.5", "number"),
            ("pm10", "PM10", "number")
        ],
        "columns": [
            "id", "area_name", "record_date",
            "aqi", "pm25", "pm10"
        ]
    },

    "utilities": {
        "table": "utility_data",
        "title": "Electricity and Water",
        "fields": [
            ("record_date", "Date", "date"),
            ("electricity_kwh", "Electricity (kWh)", "number"),
            ("water_liters", "Water (Litres)", "number"),
            ("water_ph", "Water pH", "number")
        ],
        "columns": [
            "id", "area_name", "record_date",
            "electricity_kwh", "water_liters", "water_ph"
        ]
    },

    "waste": {
        "table": "waste_data",
        "title": "Waste Management",
        "fields": [
            ("record_date", "Date", "date"),
            ("waste_kg", "Waste (kg)", "number"),
            ("recycled_kg", "Recycled Waste (kg)", "number")
        ],
        "columns": [
            "id", "area_name", "record_date",
            "waste_kg", "recycled_kg"
        ]
    }
}


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def initialize_database():

    conn = get_db()
    cursor = conn.cursor()

    # Create areas table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS areas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            area_name TEXT NOT NULL UNIQUE,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL
        )
    """)

    # ==========================================
    # DATABASE MIGRATION - FIX MISSING COLUMNS
    # ==========================================

    # Check existing columns
    cursor.execute("PRAGMA table_info(areas)")

    existing_columns = {
        column["name"] for column in cursor.fetchall()
    }

    # Add latitude column if missing
    if "latitude" not in existing_columns:
        cursor.execute("""
            ALTER TABLE areas
            ADD COLUMN latitude REAL DEFAULT 0
        """)

    # Add longitude column if missing
    if "longitude" not in existing_columns:
        cursor.execute("""
            ALTER TABLE areas
            ADD COLUMN longitude REAL DEFAULT 0
        """)

    # Update Pune area coordinates
    pune_coordinates = [
        ("Shivajinagar", 18.5308, 73.8475),
        ("Hinjewadi", 18.5912, 73.7389),
        ("Kothrud", 18.5074, 73.8077),
        ("Hadapsar", 18.5089, 73.9260),
        ("Baner", 18.5590, 73.7868)
    ]

    for area_name, latitude, longitude in pune_coordinates:
        cursor.execute("""
            UPDATE areas
            SET latitude = ?, longitude = ?
            WHERE area_name = ?
        """, (latitude, longitude, area_name))

    # ==========================================
    # TRAFFIC TABLE
    # ==========================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS traffic_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            area_id INTEGER NOT NULL,
            record_date TEXT NOT NULL,
            vehicle_count INTEGER NOT NULL,
            accident_count INTEGER NOT NULL,
            FOREIGN KEY (area_id) REFERENCES areas(id)
        )
    """)

    # ==========================================
    # POLLUTION TABLE
    # ==========================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pollution_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            area_id INTEGER NOT NULL,
            record_date TEXT NOT NULL,
            aqi REAL NOT NULL,
            pm25 REAL NOT NULL,
            pm10 REAL NOT NULL,
            FOREIGN KEY (area_id) REFERENCES areas(id)
        )
    """)

    # ==========================================
    # UTILITIES TABLE
    # ==========================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS utility_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            area_id INTEGER NOT NULL,
            record_date TEXT NOT NULL,
            electricity_kwh REAL NOT NULL,
            water_liters REAL NOT NULL,
            water_ph REAL NOT NULL,
            FOREIGN KEY (area_id) REFERENCES areas(id)
        )
    """)

    # ==========================================
    # WASTE TABLE
    # ==========================================

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS waste_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            area_id INTEGER NOT NULL,
            record_date TEXT NOT NULL,
            waste_kg REAL NOT NULL,
            recycled_kg REAL NOT NULL,
            FOREIGN KEY (area_id) REFERENCES areas(id)
        )
    """)

    # ==========================================
    # INSERT SAMPLE PUNE AREAS
    # ==========================================

    areas = [
        ("Shivajinagar", 18.5308, 73.8475),
        ("Hinjewadi", 18.5912, 73.7389),
        ("Kothrud", 18.5074, 73.8077),
        ("Hadapsar", 18.5089, 73.9260),
        ("Baner", 18.5590, 73.7868)
    ]

    cursor.execute("SELECT COUNT(*) FROM areas")

    if cursor.fetchone()[0] == 0:
        cursor.executemany("""
            INSERT INTO areas
            (area_name, latitude, longitude)
            VALUES (?, ?, ?)
        """, areas)

    # ==========================================
    # INSERT SAMPLE DATA
    # ==========================================

    cursor.execute("SELECT COUNT(*) FROM traffic_data")

    if cursor.fetchone()[0] == 0:

        area_rows = cursor.execute(
            "SELECT id, area_name FROM areas"
        ).fetchall()

        today = date.today()

        for area in area_rows:

            area_id = area["id"]

            for day_number in range(7):

                record_day = (
                    today - timedelta(days=6-day_number)
                ).isoformat()

                vehicle_count = (
                    2500 + area_id * 450 + day_number * 120
                )

                accidents = (area_id + day_number) % 4

                aqi = 65 + area_id * 12 + day_number * 3
                pm25 = 25 + area_id * 4 + day_number
                pm10 = 45 + area_id * 5 + day_number * 2

                electricity = (
                    900 + area_id * 130 + day_number * 35
                )

                water = (
                    12000 + area_id * 1500 + day_number * 250
                )

                water_ph = round(
                    7.0 + (area_id % 3) * 0.1, 1
                )

                waste = 500 + area_id * 80 + day_number * 15
                recycled = round(waste * 0.35, 2)

                cursor.execute("""
                    INSERT INTO traffic_data
                    (area_id, record_date, vehicle_count, accident_count)
                    VALUES (?, ?, ?, ?)
                """, (
                    area_id, record_day,
                    vehicle_count, accidents
                ))

                cursor.execute("""
                    INSERT INTO pollution_data
                    (area_id, record_date, aqi, pm25, pm10)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    area_id, record_day,
                    aqi, pm25, pm10
                ))

                cursor.execute("""
                    INSERT INTO utility_data
                    (area_id, record_date, electricity_kwh,
                     water_liters, water_ph)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    area_id, record_day,
                    electricity, water, water_ph
                ))

                cursor.execute("""
                    INSERT INTO waste_data
                    (area_id, record_date, waste_kg, recycled_kg)
                    VALUES (?, ?, ?, ?)
                """, (
                    area_id, record_day,
                    waste, recycled
                ))

    conn.commit()
    conn.close()


# ==========================================
# FILTER FUNCTIONS
# ==========================================

def get_filters():

    area_id = request.args.get("area", "").strip()
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()

    if area_id and not area_id.isdigit():
        area_id = ""

    return area_id, start_date, end_date


def make_conditions(alias=""):

    area_id, start_date, end_date = get_filters()

    prefix = alias + "." if alias else ""

    conditions = []
    values = []

    if area_id:
        conditions.append(prefix + "area_id = ?")
        values.append(int(area_id))

    if start_date:
        conditions.append(prefix + "record_date >= ?")
        values.append(start_date)

    if end_date:
        conditions.append(prefix + "record_date <= ?")
        values.append(end_date)

    where = (
        " WHERE " + " AND ".join(conditions)
        if conditions else ""
    )

    return where, values


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def index():

    conn = get_db()

    areas = conn.execute("""
        SELECT *
        FROM areas
        ORDER BY area_name
    """).fetchall()

    conn.close()

    return render_template("index.html", areas=areas)


# ==========================================
# DASHBOARD API
# ==========================================

@app.route("/api/dashboard-data")
def dashboard_data():

    conn = get_db()

    traffic_where, traffic_values = make_conditions("t")
    pollution_where, pollution_values = make_conditions("p")
    utility_where, utility_values = make_conditions("u")
    waste_where, waste_values = make_conditions("w")

    # Traffic statistics
    traffic = conn.execute(f"""
        SELECT
            COALESCE(SUM(t.vehicle_count), 0) AS vehicles,
            COALESCE(SUM(t.accident_count), 0) AS accidents
        FROM traffic_data t
        {traffic_where}
    """, traffic_values).fetchone()

    # Pollution statistics
    pollution = conn.execute(f"""
        SELECT
            COALESCE(AVG(p.aqi), 0) AS avg_aqi,
            COALESCE(AVG(p.pm25), 0) AS avg_pm25
        FROM pollution_data p
        {pollution_where}
    """, pollution_values).fetchone()

    # Electricity and water statistics
    utilities = conn.execute(f"""
        SELECT
            COALESCE(SUM(u.electricity_kwh), 0) AS electricity,
            COALESCE(SUM(u.water_liters), 0) AS water
        FROM utility_data u
        {utility_where}
    """, utility_values).fetchone()

    # Waste statistics
    waste = conn.execute(f"""
        SELECT
            COALESCE(SUM(w.waste_kg), 0) AS total_waste,
            COALESCE(SUM(w.recycled_kg), 0) AS recycled
        FROM waste_data w
        {waste_where}
    """, waste_values).fetchone()

    # Traffic by area
    traffic_by_area = conn.execute(f"""
        SELECT
            a.area_name,
            COALESCE(SUM(t.vehicle_count), 0) AS total
        FROM areas a
        LEFT JOIN traffic_data t
            ON a.id = t.area_id
        {traffic_where}
        GROUP BY a.id
        ORDER BY a.area_name
    """, traffic_values).fetchall()

    # Pollution trend
    pollution_trend = conn.execute(f"""
        SELECT
            p.record_date,
            ROUND(AVG(p.aqi), 1) AS avg_aqi
        FROM pollution_data p
        {pollution_where}
        GROUP BY p.record_date
        ORDER BY p.record_date
    """, pollution_values).fetchall()

    # Energy by area
    energy_by_area = conn.execute(f"""
        SELECT
            a.area_name,
            COALESCE(SUM(u.electricity_kwh), 0) AS total
        FROM areas a
        LEFT JOIN utility_data u
            ON a.id = u.area_id
        {utility_where}
        GROUP BY a.id
        ORDER BY a.area_name
    """, utility_values).fetchall()

    # Waste by area
    waste_by_area = conn.execute(f"""
        SELECT
            a.area_name,
            COALESCE(SUM(w.waste_kg), 0) AS total,
            COALESCE(SUM(w.recycled_kg), 0) AS recycled
        FROM areas a
        LEFT JOIN waste_data w
            ON a.id = w.area_id
        {waste_where}
        GROUP BY a.id
        ORDER BY a.area_name
    """, waste_values).fetchall()

    # Map coordinates
    map_rows = conn.execute("""
        SELECT id, area_name, latitude, longitude
        FROM areas
        ORDER BY area_name
    """).fetchall()

    conn.close()

    total_waste = float(waste["total_waste"])
    recycled = float(waste["recycled"])

    recycling_rate = (
        round((recycled / total_waste) * 100, 1)
        if total_waste else 0
    )

    return jsonify({

        "stats": {
            "vehicles": int(traffic["vehicles"]),
            "accidents": int(traffic["accidents"]),
            "avg_aqi": round(float(pollution["avg_aqi"]), 1),
            "electricity": round(float(utilities["electricity"]), 1),
            "water": round(float(utilities["water"]), 1),
            "total_waste": round(total_waste, 1),
            "recycled": round(recycled, 1),
            "recycling_rate": recycling_rate
        },

        "traffic": {
            "labels": [
                row["area_name"] for row in traffic_by_area
            ],
            "values": [
                row["total"] for row in traffic_by_area
            ]
        },

        "pollution": {
            "labels": [
                row["record_date"] for row in pollution_trend
            ],
            "values": [
                row["avg_aqi"] for row in pollution_trend
            ]
        },

        "energy": {
            "labels": [
                row["area_name"] for row in energy_by_area
            ],
            "values": [
                row["total"] for row in energy_by_area
            ]
        },

        "waste": {
            "labels": [
                row["area_name"] for row in waste_by_area
            ],
            "values": [
                row["total"] for row in waste_by_area
            ],
            "recycled": [
                row["recycled"] for row in waste_by_area
            ]
        },

        "map": [
            {
                "name": row["area_name"],
                "latitude": row["latitude"],
                "longitude": row["longitude"]
            }
            for row in map_rows
        ]
    })


# ==========================================
# ADMIN PAGE
# ==========================================

@app.route("/admin")
def admin():

    module = request.args.get("module", "traffic")

    if module not in MODULES:
        module = "traffic"

    config = MODULES[module]

    conn = get_db()

    areas = conn.execute("""
        SELECT id, area_name
        FROM areas
        ORDER BY area_name
    """).fetchall()

    columns = config["columns"]
    select_columns = []

    for column in columns:

        if column == "area_name":
            select_columns.append(
                "areas.area_name AS area_name"
            )
        else:
            select_columns.append("data." + column)

    sql = f"""
        SELECT {", ".join(select_columns)}
        FROM {config["table"]} data
        JOIN areas ON data.area_id = areas.id
        ORDER BY data.record_date DESC, data.id DESC
        LIMIT 200
    """

    records = conn.execute(sql).fetchall()

    conn.close()

    return render_template(
        "admin.html",
        modules=MODULES,
        module=module,
        config=config,
        areas=areas,
        records=records
    )


# ==========================================
# ADD RECORD
# ==========================================

@app.route("/admin/add", methods=["POST"])
def add_record():

    module = request.form.get("module", "traffic")

    if module not in MODULES:
        return "Invalid module", 400

    config = MODULES[module]

    area_id = request.form.get("area_id", "").strip()

    if not area_id.isdigit():
        flash("Please select a valid area.")
        return redirect(url_for("admin", module=module))

    field_names = [
        field[0] for field in config["fields"]
    ]

    values = []

    try:

        for field in config["fields"]:

            name = field[0]
            value = request.form.get(name, "").strip()

            if not value:
                raise ValueError("All fields are required.")

            if name == "record_date":
                date.fromisoformat(value)
                values.append(value)

            else:
                number = float(value)

                if number < 0:
                    raise ValueError(
                        "Values cannot be negative."
                    )

                values.append(number)

    except ValueError as error:

        flash(
            str(error)
            if str(error)
            else "Please enter valid values."
        )

        return redirect(url_for("admin", module=module))

    columns = ["area_id"] + field_names

    placeholders = ", ".join(
        ["?"] * len(columns)
    )

    conn = get_db()

    conn.execute(
        f"""
        INSERT INTO {config['table']}
        ({', '.join(columns)})
        VALUES ({placeholders})
        """,
        [int(area_id)] + values
    )

    conn.commit()
    conn.close()

    flash("Record added successfully.")

    return redirect(url_for("admin", module=module))


# ==========================================
# UPDATE RECORD
# ==========================================

@app.route(
    "/admin/update/<module>/<int:record_id>",
    methods=["POST"]
)
def update_record(module, record_id):

    if module not in MODULES:
        return "Invalid module", 400

    config = MODULES[module]

    area_id = request.form.get("area_id", "").strip()

    if not area_id.isdigit():
        flash("Please select a valid area.")
        return redirect(url_for("admin", module=module))

    assignments = []
    values = []

    try:

        for field in config["fields"]:

            name = field[0]
            value = request.form.get(name, "").strip()

            if not value:
                raise ValueError("All fields are required.")

            if name == "record_date":
                date.fromisoformat(value)
                values.append(value)

            else:
                number = float(value)

                if number < 0:
                    raise ValueError(
                        "Values cannot be negative."
                    )

                values.append(number)

            assignments.append(name + " = ?")

    except ValueError as error:

        flash(
            str(error)
            if str(error)
            else "Please enter valid values."
        )

        return redirect(url_for("admin", module=module))

    assignments.append("area_id = ?")

    values.extend([
        int(area_id),
        record_id
    ])

    conn = get_db()

    conn.execute(
        f"""
        UPDATE {config['table']}
        SET {', '.join(assignments)}
        WHERE id = ?
        """,
        values
    )

    conn.commit()
    conn.close()

    flash("Record updated successfully.")

    return redirect(url_for("admin", module=module))


# ==========================================
# DELETE RECORD
# ==========================================

@app.route(
    "/admin/delete/<module>/<int:record_id>",
    methods=["POST"]
)
def delete_record(module, record_id):

    if module not in MODULES:
        return "Invalid module", 400

    conn = get_db()

    conn.execute(
        f"""
        DELETE FROM {MODULES[module]['table']}
        WHERE id = ?
        """,
        (record_id,)
    )

    conn.commit()
    conn.close()

    flash("Record deleted successfully.")

    return redirect(url_for("admin", module=module))


# ==========================================
# EXPORT CSV
# ==========================================

@app.route("/export/csv")
def export_csv():

    module = request.args.get("module", "traffic")

    if module not in MODULES:
        module = "traffic"

    config = MODULES[module]

    conn = get_db()

    columns = config["columns"]
    select_columns = []

    for column in columns:

        if column == "area_name":
            select_columns.append(
                "areas.area_name AS area_name"
            )
        else:
            select_columns.append("data." + column)

    sql = f"""
        SELECT {", ".join(select_columns)}
        FROM {config["table"]} data
        JOIN areas ON data.area_id = areas.id
        ORDER BY data.record_date DESC
    """

    rows = conn.execute(sql).fetchall()

    conn.close()

    output = io.StringIO()

    writer = csv.writer(output)

    writer.writerow(columns)

    for row in rows:
        writer.writerow([
            row[column] for column in columns
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            f"attachment; filename=smartcity_{module}_report.csv"
        }
    )


# ==========================================
# EXPORT PDF REPORT
# ==========================================

@app.route("/export/pdf")
def export_pdf():

    conn = get_db()

    summary = conn.execute("""
        SELECT
            (SELECT COALESCE(SUM(vehicle_count), 0)
             FROM traffic_data) AS vehicles,

            (SELECT COALESCE(AVG(aqi), 0)
             FROM pollution_data) AS aqi,

            (SELECT COALESCE(SUM(electricity_kwh), 0)
             FROM utility_data) AS electricity,

            (SELECT COALESCE(SUM(water_liters), 0)
             FROM utility_data) AS water,

            (SELECT COALESCE(SUM(waste_kg), 0)
             FROM waste_data) AS waste,

            (SELECT COALESCE(SUM(recycled_kg), 0)
             FROM waste_data) AS recycled
    """).fetchone()

    area_rows = conn.execute("""
        SELECT
            areas.area_name,
            COALESCE(
                SUM(traffic_data.vehicle_count), 0
            ) AS vehicles
        FROM areas
        LEFT JOIN traffic_data
            ON areas.id = traffic_data.area_id
        GROUP BY areas.id
        ORDER BY areas.area_name
    """).fetchall()

    conn.close()

    buffer = io.BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4
    )

    styles = getSampleStyleSheet()

    story = []

    story.append(
        Paragraph(
            "SmartCity 360 - Pune City Report",
            styles["Title"]
        )
    )

    story.append(Spacer(1, 12))

    story.append(
        Paragraph(
            "This report contains sample city analytics "
            "generated by the SmartCity 360 application.",
            styles["BodyText"]
        )
    )

    story.append(Spacer(1, 18))

    summary_data = [
        ["Indicator", "Value"],
        [
            "Total vehicles recorded",
            str(summary["vehicles"])
        ],
        [
            "Average AQI",
            f'{summary["aqi"]:.1f}'
        ],
        [
            "Electricity consumption (kWh)",
            f'{summary["electricity"]:.1f}'
        ],
        [
            "Water usage (litres)",
            f'{summary["water"]:.1f}'
        ],
        [
            "Total waste (kg)",
            f'{summary["waste"]:.1f}'
        ],
        [
            "Recycled waste (kg)",
            f'{summary["recycled"]:.1f}'
        ]
    ]

    table = Table(
        summary_data,
        colWidths=[260, 180]
    )

    table.setStyle(TableStyle([
        (
            "BACKGROUND",
            (0, 0), (-1, 0),
            colors.HexColor("#263b70")
        ),
        (
            "TEXTCOLOR",
            (0, 0), (-1, 0),
            colors.white
        ),
        (
            "GRID",
            (0, 0), (-1, -1),
            0.5, colors.grey
        ),
        (
            "PADDING",
            (0, 0), (-1, -1),
            8
        ),
        (
            "ROWBACKGROUNDS",
            (0, 1), (-1, -1),
            [
                colors.white,
                colors.HexColor("#eef2f8")
            ]
        )
    ]))

    story.append(table)

    story.append(Spacer(1, 20))

    story.append(
        Paragraph(
            "Traffic by Area",
            styles["Heading2"]
        )
    )

    area_data = [
        ["Area", "Total Vehicles"]
    ]

    for row in area_rows:
        area_data.append([
            row["area_name"],
            str(row["vehicles"])
        ])

    area_table = Table(
        area_data,
        colWidths=[260, 180]
    )

    area_table.setStyle(TableStyle([
        (
            "BACKGROUND",
            (0, 0), (-1, 0),
            colors.HexColor("#263b70")
        ),
        (
            "TEXTCOLOR",
            (0, 0), (-1, 0),
            colors.white
        ),
        (
            "GRID",
            (0, 0), (-1, -1),
            0.5, colors.grey
        ),
        (
            "PADDING",
            (0, 0), (-1, -1),
            8
        )
    ]))

    story.append(area_table)

    document.build(story)

    buffer.seek(0)

    return Response(
        buffer.getvalue(),
        mimetype="application/pdf",
        headers={
            "Content-Disposition":
            "attachment; filename=SmartCity360_Pune_Report.pdf"
        }
    )


# ==========================================
# ERROR HANDLER
# ==========================================

@app.errorhandler(404)
def page_not_found(error):

    return (
        "Page not found. Please return to the dashboard.",
        404
    )


# ==========================================
# RUN APPLICATION
# ==========================================

initialize_database()

if __name__ == "__main__":
    app.run(debug=True)