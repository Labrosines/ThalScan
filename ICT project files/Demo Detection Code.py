EXPECTED_LEN = 174
TARGET_IDX = 96
OUTCOMES = {"C": "Mutation detected", "G": "Normal/No mutation"}

with open("lol.txt") as f:
    for idx, line in enumerate(f,start=1):
        seq = line.strip().upper()
        if not seq or seq.startswith(">"):
            continue
        bad_char = set(seq) - set("ACGT")
        if bad_char:
            status = f"Error: Invalid characters: {bad_char}"
        elif len(seq) != EXPECTED_LEN:
            status = f"Error: Expected {EXPECTED_LEN} bp, got {len(seq)}"
        else:
            base = seq[TARGET_IDX]
            status = OUTCOMES.get(base, f"Error: Unexpected base '{base}'")

        print(f"Sequence {idx}: {status}")