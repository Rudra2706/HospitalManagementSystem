from modules.database import get_connection

try:
    connection = get_connection()

    if connection.is_connected():
        print("Successfully connected to MySQL!")
        print("Database: hospital_management")

except Exception as error:
    print("Connection failed:", error)

finally:
    if "connection" in locals() and connection.is_connected():
        connection.close()
        print("Connection closed.")