from app import app

'''
http://localhost:5000/
.\venv\Scripts\Activate.ps1
'''

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
