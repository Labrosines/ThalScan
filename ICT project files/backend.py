from flask import Flask, render_template, request
import mysql.connector
from datetime import datetime

app = Flask(__name__)

# --- 1. MYSQL DATABASE CONNECTION ---
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        port = 3305,
        user="root",          # Default XAMPP username
        password="Aashir2007**",          # Default XAMPP password
        database="thalscan_db_v2"
    )

# --- 2. YOUR MUTATION DETECTION LOGIC ---
EXPECTED_LEN = 174
TARGET_IDX = 96
OUTCOMES = {"C": "Mutation detected", "G": "Normal/No mutation"}

def detect_mutation(raw_input):
    # Clean FASTA header lines and join sequence lines
    lines = [line.strip().upper() for line in raw_input.strip().splitlines() if line.strip() and not line.strip().startswith(">")]
    seq = "".join(lines)

    if not seq:
        return {"error": "Empty sequence submitted. Please paste a 174 bp DNA sequence or load a patient."}

    # Check for invalid characters using your set difference logic
    bad_char = set(seq) - set("ACGT")
    if bad_char:
        return {"error": f"Invalid characters detected: {', '.join(sorted(bad_char))}"}

    # Check exact sequence length (174 bp)
    if len(seq) != EXPECTED_LEN:
        return {"error": f"Expected {EXPECTED_LEN} bp, got {len(seq)} bp"}

    # Check base at index 96 (position 97)
    base = seq[TARGET_IDX]
    if base not in OUTCOMES:
        return {"error": f"Unexpected base '{base}' at position {TARGET_IDX + 1}"}

    status = OUTCOMES[base]
    return {
        "clean_seq": seq,
        "target_position": TARGET_IDX + 1,   # 97 (1-based for MySQL)
        "detected_nucleotide": base,
        "status": status,
        "is_mutated": (base == "C"),
        "details": f"Base '{base}' found at index {TARGET_IDX} (position {TARGET_IDX + 1} of {EXPECTED_LEN} bp)."
    }

# --- 3. FLASK WEB INTERFACE & DATABASE BRIDGE ---
@app.route("/", methods=["GET", "POST"])
def index():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch reference_id for HBB from MySQL
    cursor.execute("SELECT reference_id, gene_symbol, accession_version FROM reference_genes WHERE gene_symbol = 'HBB' LIMIT 1")
    ref_record = cursor.fetchone()

    # Fetch stored patient samples for the dropdown menu
    cursor.execute("SELECT patient_id, sample_code, blood_group FROM patient_sequences ORDER BY patient_id")
    patients = cursor.fetchall()

    report = None
    selected_seq = ""
    selected_patient_id = ""

    if request.method == "POST":
        action = request.form.get("action")
        selected_patient_id = request.form.get("patient_id", "")

        # Button 1: Load sequence from MySQL into the webpage text box
        if action == "load_patient" and selected_patient_id:
            cursor.execute("SELECT raw_sequence FROM patient_sequences WHERE patient_id = %s", (selected_patient_id,))
            row = cursor.fetchone()
            if row:
                selected_seq = row["raw_sequence"]

        # Button 2: Run your Python algorithm & save output back to MySQL
        elif action == "run_scan":
            pasted_seq = request.form.get("dna_sequence", "")
            blood_group = request.form.get("blood_group") or None
            selected_seq = pasted_seq

            result = detect_mutation(pasted_seq)

            if "error" in result:
                report = {"error": result["error"]}
            else:
                clean_seq = result["clean_seq"]
                target_patient_id = None
                sample_code_label = ""

                # Check if the scanned sequence belongs to an existing patient record
                if selected_patient_id:
                    cursor.execute(
                        "SELECT patient_id, sample_code, raw_sequence FROM patient_sequences WHERE patient_id = %s",
                        (selected_patient_id,)
                    )
                    existing = cursor.fetchone()
                    if existing and existing["raw_sequence"].strip().upper() == clean_seq:
                        target_patient_id = existing["patient_id"]
                        sample_code_label = existing["sample_code"]

                # If manually pasted, register it in patient_sequences first (Foreign Key requirement)
                if target_patient_id is None:
                    sample_code_label = f"CUSTOM-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
                    cursor.execute(
                        "INSERT INTO patient_sequences (sample_code, blood_group, raw_sequence) VALUES (%s, %s, %s)",
                        (sample_code_label, blood_group, clean_seq)
                    )
                    target_patient_id = cursor.lastrowid

                # Save result into MySQL scan_results table
                cursor.execute("""
                    INSERT INTO scan_results
                        (patient_id, reference_id, scanned_sequence, target_position, detected_nucleotide, status)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    target_patient_id,
                    ref_record["reference_id"],
                    clean_seq,
                    result["target_position"],
                    result["detected_nucleotide"],
                    result["status"]
                ))
                conn.commit()

                result["scan_id"] = cursor.lastrowid
                result["sample_code"] = sample_code_label
                result["gene_info"] = f"{ref_record['gene_symbol']} ({ref_record['accession_version']})"
                report = result

                # Refresh dropdown list
                cursor.execute("SELECT patient_id, sample_code, blood_group FROM patient_sequences ORDER BY patient_id")
                patients = cursor.fetchall()

    # Fetch live logs from your MySQL view to show on the webpage
    cursor.execute("SELECT * FROM scan_result_details ORDER BY scan_id DESC LIMIT 10")
    recent_logs = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "index.html",
        patients=patients,
        selected_seq=selected_seq,
        selected_patient_id=str(selected_patient_id),
        report=report,
        recent_logs=recent_logs
    )

if __name__ == "__main__":
    app.run(debug=True)
