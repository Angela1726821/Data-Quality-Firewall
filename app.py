import pandas as pd
import streamlit as st

from profiler import build_profile, save_profile
from validator import load_profile, validate_data


st.set_page_config(
    page_title="Data Quality Firewall",
    page_icon="🛡️",
    layout="wide",
)

st.title("🛡️ Data Quality Firewall")

st.subheader("1. Învață din fișierul curat")

clean_file = st.file_uploader(
    "Alege fișierul CSV curat",
    type="csv",
    key="clean_file",
)

if clean_file is not None:
    try:
        clean_df = pd.read_csv(clean_file)

        st.write(
            f"**Rânduri:** {len(clean_df)} · "
            f"**Coloane:** {len(clean_df.columns)}"
        )
        st.dataframe(clean_df.head(10), use_container_width=True)

        if st.button("Învață și salvează profilul"):
            profile = build_profile(clean_df)
            save_profile(profile)
            st.success("Profilul curat a fost salvat.")

    except Exception as error:
        st.error(f"Nu am putut citi fișierul: {error}")


st.divider()
st.subheader("2. Verifică un fișier nou")

new_file = st.file_uploader(
    "Alege fișierul CSV pe care vrei să-l verifici",
    type="csv",
    key="new_file",
)

if new_file is not None:
    try:
        file_bytes = new_file.getvalue()
        file_id = new_file.name + str(new_file.size)
        new_df = pd.read_csv(new_file)

        if st.button("Verifică fișierul"):
            try:
                profile = load_profile()
                findings = validate_data(new_df, profile)

                st.session_state["findings"] = findings
                st.session_state["validated_file_id"] = file_id

            except FileNotFoundError as error:
                st.error(str(error))

        if st.session_state.get("validated_file_id") == file_id:
            findings = st.session_state["findings"]

            if findings:
                st.warning(f"Am găsit {len(findings)} probleme.")

                report_df = pd.DataFrame(findings)
                st.dataframe(report_df, use_container_width=True)

                st.download_button(
                    label="Descarcă raportul CSV",
                    data=report_df.to_csv(index=False).encode("utf-8-sig"),
                    file_name="raport_calitate.csv",
                    mime="text/csv",
                )
            else:
                st.success("Nu am găsit problemele urmărite.")

    except Exception as error:
        st.error(f"Nu am putut citi fișierul: {error}")