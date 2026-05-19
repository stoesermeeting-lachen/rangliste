import streamlit as st
from google.oauth2.service_account import Credentials
import gspread
import pandas as pd

# Konfiguration der Seite
st.set_page_config(page_title="STV Wettkampf-App", page_icon="🏆", layout="centered")

# 1. Verbindung zu Google Sheets herstellen via Streamlit Secrets
def init_connection():
    # Wir ziehen uns die Credentials direkt aus den verschlüsselten Streamlit Secrets
    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = Credentials.from_service_account_info(
        st.secrets["gcloud"], 
        scopes=scope
    )
    client = gspread.authorize(creds)
    return client

try:
    client = init_connection()
    # Ersetze dies mit dem exakten Namen deines Google Sheets
    sheet = client.open("Wettkampf_Resultate").worksheet("Resultate")
except Exception as e:
    st.error(f"Fehler bei der Verbindung zu Google Sheets: {e}")
    st.info("Bitte überprüfe deine Streamlit Secrets (gcloud).")

# 2. Mathematische Notenberechnung gemäss STV-Richtlinien (Aktive)
def berechne_note(disziplin, geschlecht, weite):
    if weite <= 0:
        return 3.00
    
    note = 3.00
    if disziplin == "Steinstossen":
        if geschlecht == "Männlich":
            # Männer Aktive: 10m = Note 10, 8m = Note 8, 6m = Note 6
            note = weite 
        else:
            # Frauen Aktive: 6kg Stein 
            note = (weite + 2)
            
    elif disziplin == "Kugelstossen":
        if geschlecht == "Männlich":
            # Männer Aktive (5kg Kugel)
            note = ((weite +0.5) / 1.5) 
        else:
            # Frauen Aktive (4kg Kugel)
            note = weite

    # Begrenzungen einhalten (Maximal Note 10, Minimal Note 3)
    if note > 10.0:
        note = 10.00
    elif note < 3.0:
        note = 3.00
        
    return round(note, 2)

# --- Benutzeroberfläche (UI) ---
st.title("🏆 STV Wettkampf-Daten erfassen")
st.write("Trage hier die Resultate ein. Die Notenberechnung erfolgt automatisch für die Kategorie **Aktive**.")

# Formular für die Dateneingabe
with st.form("wettkampf_form", clear_on_submit=True):
    col1, col2 = st.columns(2)
    
    with col1:
        name = st.text_input("Name *")
        jahrgang = st.number_input("Jahrgang", min_value=1930, max_value=2026, value=2000, step=1)
        geschlecht = st.selectbox("Geschlecht", ["Männlich", "Weiblich"])
        
    with col2:
        verein = st.text_input("Verein / Riege")
        disziplin = st.selectbox("Disziplin", ["Steinstossen", "Kugelstossen"])
        resultat = st.number_input("Resultat (in Metern, z.B. 8.45)", min_value=0.0, max_value=30.0, value=0.0, step=0.01, format="%.2f")

    submit_button = st.form_submit_button(label="Resultat speichern")

# Wenn der Button geklickt wird
if submit_button:
    if name.strip() == "":
        st.warning("Bitte gib einen Namen ein, bevor du speicherst.")
    elif resultat == 0.0:
        st.warning("Ein Resultat von 0.00 m ist ungültig.")
    else:
        # Note berechnen
        note_final = berechne_note(disziplin, geschlecht, resultat)
        
        # Datenzeile für Google Sheets vorbereiten
        neue_zeile = [name, int(jahrgang), geschlecht, verein, disziplin, resultat, note_final]
        
        try:
            # Zeile an das Google Sheet anhängen
            sheet.append_row(neue_zeile)
            st.success(True)
            st.balloons()
            st.metric(label=f"Erfolgreich gespeichert! Erreichte Note für {name}:", value=f"{note_final} Pkt.")
        except Exception as e:
            st.error(f"Daten konnten nicht gespeichert werden: {e}")

# Live-Rangliste / Übersicht der bereits eingetragenen Daten anzeigen
st.divider()
st.subheader("📊 Aktuelle Resultate im Google Sheet")

try:
    # Daten aus Sheet laden und formatiert anzeigen
    daten = sheet.get_all_records()
    if daten:
        df = pd.DataFrame(daten)
        st.dataframe(df, use_container_width=True)
    else:
        st.info("Noch keine Resultate eingetragen.")
except Exception as e:
    st.write("Lade aktuelle Rangliste...")