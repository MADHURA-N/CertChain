import streamlit as st
import hashlib
import json
import time

st.set_page_config(page_title="CertChain", page_icon="🎓", layout="centered")

# PARTICIPANTS 

PARTICIPANTS = {
    "University A": "university",
    "University B": "university",
    "Student": "student",
    "Employer": "employer",
}


# FUNCTIONS

def make_hash(data):
    """Return the SHA-256 hash of a dictionary."""
    text = json.dumps(data, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()


def make_block(action, certificate_id, certificate_hash):
    """Create a block linked to the previous block."""
    previous_block = st.session_state.chain[-1]

    block = {
        "number": len(st.session_state.chain),
        "time": time.time(),
        "action": action,
        "certificate_id": certificate_id,
        "certificate_hash": certificate_hash,
        "previous_hash": previous_block["block_hash"],
    }

    block["block_hash"] = make_hash(block)
    st.session_state.chain.append(block)


def check_blockchain():
    """Check each block's hash and its link to the previous block."""
    for position, block in enumerate(st.session_state.chain):
        saved_hash = block["block_hash"]

        block_data = {
            key: value for key, value in block.items()
            if key != "block_hash"
        }

        if make_hash(block_data) != saved_hash:
            return False

        if position > 0:
            previous_block = st.session_state.chain[position - 1]
            if block["previous_hash"] != previous_block["block_hash"]:
                return False

    return True


def make_genesis_block():
    """The first block in the chain."""
    block = {
        "number": 0,
        "time": time.time(),
        "action": "GENESIS",
        "certificate_id": "NONE",
        "certificate_hash": "NONE",
        "previous_hash": "0",
    }
    block["block_hash"] = make_hash(block)
    return block


# APP DATA 

if "chain" not in st.session_state:
    st.session_state.chain = [make_genesis_block()]
    st.session_state.certificates = {}
    st.session_state.next_id = 1


# DASHBOARD 

st.title("🎓 CertChain")
st.subheader("Academic Certificate Verification using Blockchain")

st.write(
    "Universities issue certificates, students share them "
    "and employers check whether the certificates are genuine."
    
)

st.write(
    "This is a simple educational blockchain simulation. "
    "It demonstrates SHA-256 hashing, linked blocks and certificate revocation. "
    "It does not run a real multi-computer blockchain network."
)

st.sidebar.header("Choose participant")
participant = st.sidebar.selectbox("Login as", list(PARTICIPANTS.keys()))
role = PARTICIPANTS[participant]

page = st.sidebar.radio(
    "Dashboard",
    [
        "Home",
        "Issue Certificate",
        "Verify Certificate",
        "Revoke Certificate",
        "View Blockchain",
    ],
)

st.sidebar.caption(f"Current participant: {participant}")


# HOME PAGE 

if page == "Home":
    st.header("Project Overview")

    col1, col2 = st.columns(2)
    col1.metric("Certificates issued", len(st.session_state.certificates))
    col2.metric("Blocks in chain", len(st.session_state.chain))

    if check_blockchain():
        st.success("Blockchain status: Valid")
    else:
        st.error("Blockchain status: Invalid")

    st.markdown("### How the system works")
    st.markdown(
        """
        1. A university enters a student's academic details.
        2. The system creates a SHA-256 hash of those details.
        3. The hash is stored in a new block.
        4. Each block contains the previous block's hash.
        5. An employer uploads the certificate to verify it.
        6. The issuing university can revoke its certificate.
        """
    )

    st.markdown("### Participants")
    st.markdown(
        """
        - **University A and University B:** issue and revoke their own certificates.
        - **Student:** receives and shares the certificate file.
        - **Employer:** verifies a certificate.
        """
    )


# ISSUE CERTIFICATE

elif page == "Issue Certificate":
    st.header("University Portal – Issue Certificate")

    if role != "university":
        st.warning("Only a university can issue certificates.")
    else:
        with st.form("issue_form"):
            student_name = st.text_input("Student name")
            degree = st.text_input("Degree", placeholder="Example: M.Sc.")
            course = st.text_input("Course", placeholder="Example: Data Science")
            year = st.number_input("Graduation year", 2000, 2100, 2026)
            marks = st.number_input("Marks (%)", 0.0, 100.0, 80.0, step=0.5)

            issue_clicked = st.form_submit_button("Issue Certificate")

        if issue_clicked:
            if not student_name.strip() or not degree.strip() or not course.strip():
                st.error("Please fill in all fields.")
            else:
                certificate_id = f"CERT-{st.session_state.next_id:04d}"
                st.session_state.next_id += 1

                certificate_data = {
                    "certificate_id": certificate_id,
                    "student_name": student_name.strip(),
                    "degree": degree.strip(),
                    "course": course.strip(),
                    "year": int(year),
                    "marks": float(marks),
                    "issuer": participant,
                }

                certificate_hash = make_hash(certificate_data)

                st.session_state.certificates[certificate_id] = {
                    "data": certificate_data,
                    "hash": certificate_hash,
                    "status": "VALID",
                    "issuer": participant,
                }

                make_block("ISSUED", certificate_id, certificate_hash)

                # This is the file the student can share with an employer.
                certificate_file = {
                    "certificate": certificate_data,
                    "certificate_hash": certificate_hash,
                }

                st.success("Certificate issued successfully!")
                st.write("Certificate ID:", certificate_id)
                st.write("SHA-256 hash:")
                st.code(certificate_hash)

                st.download_button(
                    "Download Certificate (JSON)",
                    data=json.dumps(certificate_file, indent=4),
                    file_name=f"{certificate_id}.json",
                    mime="application/json",
                )


# VERIFY CERTIFICATE 

elif page == "Verify Certificate":
    st.header("Employer Portal – Verify Certificate")

    if role not in ("employer", "university"):
        st.warning("Select Employer or a University to verify certificates.")
    else:
        uploaded_file = st.file_uploader(
            "Upload the certificate JSON file",
            type=["json"],
        )

        if uploaded_file is not None:
            try:
                uploaded_data = json.load(uploaded_file)
                certificate_data = uploaded_data["certificate"]
                uploaded_hash = uploaded_data["certificate_hash"]
                certificate_id = certificate_data["certificate_id"]

                st.write("Certificate ID:", certificate_id)

                if certificate_id not in st.session_state.certificates:
                    st.error("NOT FOUND – This certificate is not in the ledger.")
                else:
                    saved_certificate = st.session_state.certificates[certificate_id]
                    calculated_hash = make_hash(certificate_data)

                    st.write("Submitted document hash:")
                    st.code(calculated_hash)

                    if not check_blockchain():
                        st.error("BLOCKCHAIN INVALID – The chain integrity check failed.")
                    elif calculated_hash != uploaded_hash:
                        st.error("TAMPERED – The uploaded document has been changed.")
                    elif uploaded_hash != saved_certificate["hash"]:
                        st.error("TAMPERED – The hash does not match the issued certificate.")
                    elif saved_certificate["status"] == "REVOKED":
                        st.warning("REVOKED – This certificate was issued but later revoked.")
                    else:
                        st.success("GENUINE – Hash matches and certificate is not revoked.")

                    st.write("Issuer:", saved_certificate["issuer"])
                    st.write("Current status:", saved_certificate["status"])

            except (json.JSONDecodeError, KeyError, TypeError):
                st.error("This file is not a valid CertChain certificate.")

        st.caption("Verification uses the local ledger in this demo; no university server is contacted.")


# REVOKE CERTIFICATE

elif page == "Revoke Certificate":
    st.header("University Portal – Revoke Certificate")

    if role != "university":
        st.warning("Only a university can revoke certificates.")
    else:
        certificate_id = st.text_input("Enter certificate ID")

        if st.button("Revoke Certificate"):
            certificate = st.session_state.certificates.get(certificate_id.strip())

            if certificate is None:
                st.error("Certificate not found.")
            elif certificate["issuer"] != participant:
                st.error("You can only revoke certificates issued by your university.")
            elif certificate["status"] == "REVOKED":
                st.warning("This certificate is already revoked.")
            else:
                certificate["status"] = "REVOKED"
                make_block("REVOKED", certificate_id.strip(), certificate["hash"])
                st.success("Certificate revoked. A new block records this action.")


# VIEW BLOCKCHAIN 

elif page == "View Blockchain":
    st.header("Blockchain Ledger")

    if check_blockchain():
        st.success("Blockchain integrity: VALID")
    else:
        st.error("Blockchain integrity: INVALID")

    for block in st.session_state.chain:
        with st.expander(f"Block {block['number']} – {block['action']}"):
            st.write("Certificate ID:", block["certificate_id"])
            st.write("Certificate hash:", block["certificate_hash"])
            st.write("Previous block hash:", block["previous_hash"])
            st.write("Block hash:", block["block_hash"])

    st.caption(
        "Each block stores the previous block's hash. "
        "Changing an earlier block breaks the chain-link check."
    )


# FOOTER 

st.sidebar.divider()

