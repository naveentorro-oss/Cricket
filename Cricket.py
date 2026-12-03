import hmac
from datetime import date
from io import BytesIO
from urllib.parse import urlsplit, urlunsplit

import pandas as pd
import psycopg
import streamlit as st
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.utils import get_column_letter
from PIL import Image as PILImage

st.set_page_config(page_title="Cricket Player Registration", page_icon="🏏", layout="centered")

st.title("🏏 Cricket Player Entry Form")
st.write("Fill out the details below to register a player into the squad database.")


def get_database_url():
    """Use configured PostgreSQL URL; replace Supabase direct DB host with pooler when configured."""
    database_url = st.secrets.get("database_url", "").strip()
    if not database_url:
        return ""

    # Direct Supabase database hostnames can be unavailable from IPv4-only runtimes.
    # Use Supabase's Session pooler connection string in secrets when this occurs.
    parsed = urlsplit(database_url)
    if parsed.hostname and parsed.hostname.startswith("db.") and parsed.hostname.endswith(".supabase.co"):
        st.warning(
            "The configured Supabase direct database hostname may not resolve from this host. "
            "In Supabase, open Connect → Session pooler and replace database_url with the full "
            "PostgreSQL URI provided there (typically host *.pooler.supabase.com)."
        )
    return database_url


def initialize_database(database_url):
    """Create the player table if it does not already exist."""
    with psycopg.connect(database_url) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS cricket_players (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                name TEXT NOT NULL,
                jersey_number INTEGER NOT NULL,
                jersey_name TEXT NOT NULL,
                jersey_upper_size TEXT NOT NULL,
                jersey_lower_size TEXT NOT NULL,
                phone_number TEXT NOT NULL,
                role TEXT NOT NULL,
                batting TEXT NOT NULL,
                bowling TEXT NOT NULL,
                captain TEXT NOT NULL,
                photo BYTEA,
                dob DATE NOT NULL,
                notes TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )


def save_player(database_url, player):
    """Persist a submitted player using a parameterized query."""
    with psycopg.connect(database_url) as connection:
        connection.execute(
            """
            INSERT INTO cricket_players (
                name, jersey_number, jersey_name, jersey_upper_size,
                jersey_lower_size, phone_number, role, batting, bowling,
                captain, photo, dob, notes
            ) VALUES (
                %(name)s, %(jersey_number)s, %(jersey_name)s, %(jersey_upper_size)s,
                %(jersey_lower_size)s, %(phone_number)s, %(role)s, %(batting)s,
                %(bowling)s, %(captain)s, %(photo)s, %(dob)s, %(notes)s
            )
            """,
            player,
        )


def load_players(database_url):
    """Load persisted players for the authenticated administrator."""
    with psycopg.connect(database_url) as connection:
        return connection.execute(
            """
            SELECT name, jersey_number, jersey_name, jersey_upper_size,
                   jersey_lower_size, phone_number, role, batting, bowling,
                   captain, photo, dob, notes
            FROM cricket_players
            ORDER BY id
            """
        ).fetchall()


database_url = get_database_url()
if database_url:
    try:
        initialize_database(database_url)
    except Exception as error:
        st.error(f"Could not connect to the online database: {error}")
        st.stop()
else:
    st.warning("Database is not configured. Add database_url to the app's Streamlit secrets before accepting registrations.")

# Registration form
with st.form("player_entry_form", clear_on_submit=True):
    st.subheader("Personal Details")
    col1, col2 = st.columns(2)

    with col1:
        full_name = st.text_input("Full Name *", placeholder="e.g., Virat Kohli")
        dob = st.date_input("Date of Birth", min_value=date(1970, 1, 1), max_value=date.today())
        phone_number = st.text_input("Player Phone Number", placeholder="e.g., 999 123 4567")
        jersey_upper_size = st.selectbox(
            "Jersey Upper Size", ["Not specified", "XS", "S", "M", "L", "XL", "XXL", "XXXL"]
        )

    with col2:
        jersey_number = st.number_input("Jersey Number *", min_value=1, max_value=999, step=1)
        jersey_name = st.text_input("Jersey Name", placeholder="e.g., Virat Kohli")
        jersey_lower_size = st.selectbox(
            "Jersey Lower Size", ["Not specified", "XS", "S", "M", "L", "XL", "XXL", "XXXL"]
        )

    uploaded_photo = st.file_uploader(
        "Player Photo (optional)", type=["jpg", "jpeg", "png", "webp"], max_upload_size=10
    )
    if uploaded_photo is not None:
        st.image(uploaded_photo, alt="Uploaded player photo", width=160)

    st.subheader("Playing Profile")
    col3, col4 = st.columns(2)

    with col3:
        role = st.selectbox(
            "Primary Role *",
            ["Batsman", "Bowler", "Batting All-Rounder", "Bowling All-Rounder", "Wicket-Keeper"],
        )
        batting_style = st.radio("Batting Style", ["Right-Handed", "Left-Handed"], horizontal=True)

    with col4:
        bowling_style = st.selectbox(
            "Bowling Style",
            [
                "None",
                "Right-Arm Medium",
                "Right-Arm Off Spin",
                "Right-Arm Leg Spin",
                "Left-Arm Medium",
                "Left-Arm Orthodox",
                "Left-Arm Chinaman",
            ],
        )
        is_captain = st.checkbox("Team Captain")

    notes = st.text_area("Additional Notes / Injury Status", placeholder="Any fitness updates or special remarks...")
    submitted = st.form_submit_button("Register Player", use_container_width=True, disabled=not database_url)

if submitted:
    if not full_name.strip():
        st.error("⚠️ Player's Full Name is required!")
    else:
        player_data = {
            "name": full_name.strip(),
            "jersey_number": jersey_number,
            "jersey_name": jersey_name.strip() or "Unassigned",
            "jersey_upper_size": jersey_upper_size,
            "jersey_lower_size": jersey_lower_size,
            "phone_number": phone_number.strip(),
            "role": role,
            "batting": batting_style,
            "bowling": bowling_style,
            "captain": "Yes" if is_captain else "No",
            "photo": uploaded_photo.getvalue() if uploaded_photo is not None else None,
            "dob": dob,
            "notes": notes.strip(),
        }
        try:
            save_player(database_url, player_data)
            st.success(f"✅ **{full_name.strip()}** has been saved to the online roster!")
        except Exception as error:
            st.error(f"Could not save this registration: {error}")

# Only the administrator can view the saved roster or download its Excel export.
admin_password = st.secrets.get("admin_password", "")
with st.sidebar:
    st.subheader("Administrator")
    if admin_password:
        entered_password = st.text_input("Admin password", type="password")
    else:
        entered_password = ""
        st.info("Configure admin_password in Streamlit secrets to access the private roster and Excel download.")

if entered_password and admin_password and hmac.compare_digest(entered_password, admin_password):
    try:
        rows = load_players(database_url)
        columns = [
            "Name", "Jersey #", "Jersey Name", "Jersey Upper Size", "Jersey Lower Size",
            "Phone Number", "Role", "Batting", "Bowling", "Captain", "Photo", "DOB", "Notes",
        ]
        players = [dict(zip(columns, row)) for row in rows]
        if not players:
            st.info("No players have registered yet.")
        else:
            st.divider()
            st.subheader("🔒 Private Registered Squad")
            display_df = pd.DataFrame([{key: value for key, value in player.items() if key != "Photo"} for player in players])
            st.dataframe(display_df, width="stretch")

            photos = [player for player in players if player["Photo"] is not None]
            if photos:
                st.subheader("Player Photos")
                photo_columns = st.columns(min(3, len(photos)))
                for index, player in enumerate(photos):
                    with photo_columns[index % len(photo_columns)]:
                        st.image(player["Photo"], caption=player["Name"], alt=f"{player['Name']} player photo", width=160)

            excel_file = BytesIO()
            photo_buffers = []
            with pd.ExcelWriter(excel_file, engine="openpyxl") as writer:
                display_df.to_excel(writer, index=False, sheet_name="Players")
                worksheet = writer.sheets["Players"]
                photo_column_index = len(display_df.columns) + 1
                photo_column = get_column_letter(photo_column_index)
                worksheet.cell(row=1, column=photo_column_index, value="Photo")
                worksheet.column_dimensions[photo_column].width = 18

                for row_index, player in enumerate(players, start=2):
                    if player["Photo"] is None:
                        continue
                    with PILImage.open(BytesIO(player["Photo"])) as photo:
                        photo.thumbnail((120, 90))
                        photo_buffer = BytesIO()
                        photo.convert("RGBA").save(photo_buffer, format="PNG")
                    photo_buffer.seek(0)
                    worksheet.add_image(ExcelImage(photo_buffer), f"{photo_column}{row_index}")
                    worksheet.row_dimensions[row_index].height = 72
                    photo_buffers.append(photo_buffer)

            excel_file.seek(0)
            st.download_button(
                label="📥 Download squad Excel",
                data=excel_file,
                file_name="cricket_squad.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
    except Exception as error:
        st.error(f"Could not load the online roster: {error}")
elif entered_password:
    st.error("Incorrect admin password.")
