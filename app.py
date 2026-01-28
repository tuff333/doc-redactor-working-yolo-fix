from app import create_app

# Create the Flask application
app = create_app()

if __name__ == "__main__":
    print("=" * 60)
    print("🚀 Redactor – PDF Automation & OCR Suite")
    print("=" * 60)
    print("📊 Dashboard: http://localhost:5000")
    print("📁 Uploads:   uploads/")
    print("📁 Output:    output/")
    print("📁 Database:  redactor.db")
    print("=" * 60)

    app.run(debug=True, host="0.0.0.0", port=5000)
