ColorTool - Autobody Paint Formula Adjuster
===========================================

WHAT IT DOES
------------
- Adjust a paint formula: reduce one or more basic colors and it tells you
  how many grams to ADD of the others to keep the mix correct.
- Load the original formula from a PHOTO of a handwritten card
  (Glasurit 55 and Autocolor 2K supported).


ONE-TIME SETUP
--------------
1. Install Python 3 (if you don't have it): https://www.python.org/downloads/
   On Windows, tick "Add Python to PATH" during install.

2. Open a terminal IN this ColorTool folder:
   - Mac:     right-click the folder > "New Terminal at Folder"
   - Windows: open the folder, click the address bar, type  cmd  and press Enter

3. Install the dependencies:
       pip install -r requirements.txt

4. Add your Anthropic API key:
   - Copy the file ".env.example" and rename the copy to ".env"
   - Open ".env" in a text editor and paste your key after the = sign:
       ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxxxxxx
   - Get a key at: https://console.anthropic.com/


RUN IT (DESKTOP)
----------------
   Mac:      double-click  start-mac.command
   Windows:  double-click  start-windows.bat

   (Or in the terminal:  uvicorn server:app --host 0.0.0.0 --port 8000)

   Then open your browser at:  http://localhost:8000


RUN IT ON YOUR PHONE (same WiFi)
--------------------------------
1. Start the server on your computer (see above).
2. Find your computer's local IP address:
   - Mac:     System Settings > WiFi > Details  (e.g. 192.168.1.42)
              or in terminal:  ipconfig getifaddr en0
   - Windows: in terminal:  ipconfig   (look for "IPv4 Address")
3. On your phone's browser (connected to the SAME WiFi), open:
       http://YOUR-COMPUTER-IP:8000
   example:  http://192.168.1.42:8000
4. Tap "Load from photo" - it opens your phone camera. Snap the card.


TIP: keep the terminal window open while you use the app. Close it to stop.
