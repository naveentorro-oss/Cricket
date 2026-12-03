import hmac
from datetime import date
from io import BytesIO

import pandas as pd
import streamlit as st
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.utils import get_column_letter
from PIL import Image as PILImage

st.set_page_config(page_title="Cricket Player Registration", page_icon="🏏", layout="centered")

st.title("🏏 Cricket Player Entry Form")
st.write("Fill out the details below to register a player into the squad database.")

# Initialize session state to store submitted players during the session
if "players" not in st.session_state:
    st.session_state.players = []

# Create the form
with st.form("player_entry_form", clear_on_submit=True):
    st.subheader("Personal Details")
    col1, col2 = st.columns(2)

    with col1:
        full_name = st.text_input("Full Name *", placeholder="e.g., Virat Kohli")
        dob = st.date_input("Date of Birth", min_value=date(1970, 1, 1), max_value=date.today())
        phone_number = st.text_input(
            "Player Phone Number",
            placeholder="e.g., 999 123 4567",
        )
        jersey_upper_size = st.selectbox(
            "Jersey Upper Size",
            ["Not specified", "XS", "S", "M", "L", "XL", "XXL", "XXXL"],
        )

    with col2:
        jersey_number = st.number_input("Jersey Number *", min_value=1, max_value=999, step=1)
        jersey_name = st.text_input("Jersey Name", placeholder="e.g., Virat Kohli")
        jersey_lower_size = st.selectbox(
            "Jersey Lower Size",
            ["Not specified", "XS", "S", "M", "L", "XL", "XXL", "XXXL"],
        )

    uploaded_photo = st.file_uploader(
        "Player Photo (optional)",
        type=["jpg", "jpeg", "png", "webp"],
        max_upload_size=10,
    )
    if uploaded_photo is not None:
        st.image(uploaded_photo, alt="Uploaded player photo", width=160)

    st.subheader("Playing Profile")
    col3, col4 = st.columns(2)

    with col3:
        role = st.selectbox(
            "Primary Role *",
            ["Batsman", "Bowler", "Batting All-Rounder", "Bowling All-Rounder", "Wicket-Keeper"]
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
                "Left-Arm Chinaman"
            ]
        )
        is_captain = st.checkbox("Team Captain")

    notes = st.text_area("Additional Notes / Injury Status", placeholder="Any fitness updates or special remarks...")

    # Submit button
    submitted = st.form_submit_button("Register Player", use_container_width=True)

# Handle form submission
if submitted:
    if not full_name.strip():
        st.error("⚠️ Player's Full Name is required!")
    else:
        player_data = {
            "Name": full_name.strip(),
            "Jersey #": jersey_number,
            "Jersey Name": jersey_name.strip() or "Unassigned",
            "Jersey Upper Size": jersey_upper_size,
            "Jersey Lower Size": jersey_lower_size,
            "Phone Number": phone_number.strip(),
            "Role": role,
            "Batting": batting_style,
            "Bowling": bowling_style,
            "Captain": "Yes" if is_captain else "No",
            "Photo": uploaded_photo.getvalue() if uploaded_photo is not None else None,
            "DOB": str(dob),
            "Notes": notes.strip()
        }
        st.session_state.players.append(player_data)
        st.success(f"✅ **{full_name}** has been added to the roster!")

# Display registered players table
if st.session_state.players:
    st.divider()
    st.subheader("📋 Registered Squad")
    df = pd.DataFrame(
        [{key: value for key, value in player.items() if key != "Photo"} for player in st.session_state.players]
    )
    st.dataframe(df, width="stretch")

    players_with_photos = [player for player in st.session_state.players if player["Photo"] is not None]
    if players_with_photos:
        st.subheader("Player Photos")
        photo_columns = st.columns(min(3, len(players_with_photos)))
        for index, player in enumerate(players_with_photos):
            with photo_columns[index % len(photo_columns)]:
                st.image(
                    player["Photo"],
                    caption=player["Name"],
                    alt=f"{player['Name']} player photo",
                    width=160,
                )

    excel_file = BytesIO()
    photo_buffers = []
    with pd.ExcelWriter(excel_file, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Players")
        worksheet = writer.sheets["Players"]
        photo_column_index = len(df.columns) + 1
        photo_column = get_column_letter(photo_column_index)
        worksheet.cell(row=1, column=photo_column_index, value="Photo")
        worksheet.column_dimensions[photo_column].width = 18

        for row_index, player in enumerate(st.session_state.players, start=2):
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

    # Only show the Excel download to users who know the admin password.
    admin_password = st.secrets.get("admin_password", "")
    if not admin_password:
        st.warning("Excel download is disabled until the app owner configures the admin_password secret.")
    else:
        with st.sidebar:
            st.subheader("Admin download")
            entered_password = st.text_input("Admin password", type="password")

        if entered_password and hmac.compare_digest(entered_password, admin_password):
            st.download_button(
                label="📥 Download squad Excel",
                data=excel_file,
                file_name="cricket_squad.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        elif entered_password:
            st.error("Incorrect admin password.")
