# Cricket Player Registration

Streamlit app for registering players. Player details and optional photos are stored persistently in a PostgreSQL database. The roster and Excel export are only shown after the administrator password is entered.

## Configure Streamlit Community Cloud

1. Create a PostgreSQL database with a hosted provider (for example, Supabase or Neon). Keep its connection string private.
2. In your Streamlit Community Cloud app, open **Manage app → Settings → Secrets** and add:

   ```toml
   database_url = "postgresql://USER:PASSWORD@HOST:5432/DATABASE?sslmode=require"
   admin_password = "choose-a-long-unique-password"
   ```

   Use the connection string provided by your database host. Do not commit credentials to this repository.
3. Reboot or redeploy the app. It creates the `cricket_players` table automatically. New registrations are written to PostgreSQL and remain available across app restarts.
4. Enter the admin password in the app's sidebar to view the private roster and download the Excel workbook.

Anyone who can reach the app can submit a registration, but only someone who knows the admin password can view the stored roster or download it. For stronger access control, restrict access to the Streamlit app itself as well, and rotate the admin password if it is shared.
