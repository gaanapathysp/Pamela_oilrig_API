# CredainRWA - Energy Asset Data Intake Platform

This is a "responsible rebel" prototype that copies the CredainRWA "Stage One" API spec (PDF) but delivers the "Stage Two" UI experience (video).

It uses a "Stage 1.5" mock backend with flat-file (.json and .csv) "databases" to simulate a full tokenization and ledgering process for Real World Assets (RWA).

How to Run

Setup Environment:

chmod +x credainnet.sh
./credainnet.sh setup


(This creates a conda env kosha and installs packages.)

Start the Server:

./credainnet.sh start


Run the Demo:

Open the index.html file in your browser.

Click "Start Feed".

What it Does

index.html sends raw sensor data (one record at a time) to the API.

main.py receives the data, runs a "mock 818Agent" to generate fake "Stage Two" fields (like Token IDs).

It saves this mock data to db.json and ledger.csv.

It returns the full, enriched data to the frontend.

The frontend dashboard lights up with all 12+ "Stage Two" fields.

How to Stop/Monitor

./credainnet.sh status: Check if the server is running.

./credainnet.sh logs: View the live intake logs.

./credainnet.sh stop: Stop the server.

./credainnet.sh reset: Stops, clears logs, and clears the db.json and ledger.csv files.