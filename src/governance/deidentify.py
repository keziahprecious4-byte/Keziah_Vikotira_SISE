"""Pattern 2: de-identify before training (GDPR Art 4(5), 9, 25).
Names are removed and patient IDs are replaced by a code, so the model never sees who a patient is."""
import hashlib

SALT = "demo-salt"   # in real life this secret is kept outside the code


def pseudonym(patient_id):
    return "P-" + hashlib.sha256((SALT + str(patient_id)).encode()).hexdigest()[:12]


def deidentify(df):
    safe = df.drop(columns=["name"])
    safe["patient_id"] = safe["patient_id"].map(pseudonym)
    return safe


def check_no_identifiers(df, names, ids):
    #Stops the program if a name or real patient ID is still in the data.
    if "name" in df.columns:
        raise AssertionError("name column still present")
    cells = set(df.astype(str).to_numpy().ravel())
    leaked = (set(map(str, names)) | set(map(str, ids))) & cells
    if leaked:
        raise AssertionError(f"identifiers leaked: {sorted(leaked)[:3]}")