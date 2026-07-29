from flask import Flask, request, jsonify, render_template
import sqlite3
import re

app = Flask(__name__)

# --- Database Setup ---
def init_db():
    conn = sqlite3.connect('chatbot.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, phone TEXT, city TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS admins (email TEXT PRIMARY KEY)''')
    c.execute("INSERT OR IGNORE INTO admins (email) VALUES ('admin@xyz.com')")
    c.execute("INSERT OR IGNORE INTO users (name, email, city) VALUES ('samantha', 'sam@xyz.com', 'Madrid')")
    conn.commit()
    conn.close()

# Initialize database on startup for production
init_db()

# --- Natural Language Parser ---
def process_command(command):
    command = command.lower()
    conn = sqlite3.connect('chatbot.db')
    c = conn.cursor()
    response = "I'm sorry, I didn't understand that command."

    try:
        if 'add' in command:
            add_match = re.search(r'add.*?user "(.*?)".*?phone number "(.*?)"', command)
            if add_match:
                email = add_match.group(1)
                phone = add_match.group(2)
                c.execute("INSERT INTO users (email, phone) VALUES (?, ?)", (email, phone))
                conn.commit()
                response = f"Success! Added user {email} with phone {phone}."

        elif 'remove' in command or 'delete' in command:
            delete_match = re.search(r'remove.*?user "(.*?)"', command)
            if delete_match:
                email = delete_match.group(1)
                c.execute("DELETE FROM users WHERE email = ?", (email,))
                conn.commit()
                response = f"Success! Removed user {email} from the system."

        elif 'update' in command:
            update_match = re.search(r'update (.*?)(?:\'s|s) (.*?) to (.*)', command)
            if update_match:
                name = update_match.group(1).strip()
                field = update_match.group(2).strip()
                new_value = update_match.group(3).strip()
                c.execute(f"UPDATE users SET {field} = ? WHERE name LIKE ?", (new_value, f"%{name}%"))
                conn.commit()
                response = f"Success! Updated {name}'s {field} to {new_value}."

    except Exception as e:
        response = f"An error occurred: {str(e)}"
    finally:
        conn.close()
        
    return response

# --- Routes ---
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/login', methods=['POST'])
def login():
    email = request.json.get('email', '').strip()
    conn = sqlite3.connect('chatbot.db')
    c = conn.cursor()
    c.execute("SELECT * FROM admins WHERE email = ?", (email,))
    admin = c.fetchone()
    conn.close()
    
    if admin:
        return jsonify({"success": True, "message": "Login successful!"})
    return jsonify({"success": False, "message": "Admin email not found in system."})

@app.route('/chat', methods=['POST'])
def chat():
    user_message = request.json.get('message', '')
    bot_reply = process_command(user_message)
    return jsonify({"reply": bot_reply})

if __name__ == '__main__':
    app.run(debug=True)