import speech_recognition as sr
import win32com.client
import pydirectinput
import pyautogui
from pydirectinput import press, write
from datetime import datetime
from time import sleep
import psutil

# --- CONFIGURATION ---
QUIT = False
last_spoken = ""
# Dictionary for apps: "Voice Command": "Image Name"
APP_MAP = {
    "roblox": "roblox.png",
    "discord": "discord.png",
    "github desktop": "github desktop.png",
    "steam": "steam.png"
}

# --- SETUP ---
r = sr.Recognizer()
# Improve detection speed
r.pause_threshold = 0.8  # Seconds of silence to consider the command complete
r.energy_threshold = 400
r.dynamic_energy_threshold = True

mic = sr.Microphone()
speaker = win32com.client.Dispatch("SAPI.SpVoice")

print("Setup complete. Calibrating background noise...")
with mic as source:
    r.adjust_for_ambient_noise(source, duration=1)
print("Ready.")


# --- FUNCTIONS ---

def speak(text):
    """
    Speaks text asynchronously so listening isn't blocked.
    """
    global last_spoken
    last_spoken = text.lower().replace(".", "").strip()  # Store for filtering
    print(f"Bot: {text}")

    try:
        speaker.Speak(text, 1)
    except Exception as e:
        print(f"Speech Error: {e}")


def search_all_monitors(image_path, confidence=0.8):
    """
    Attempts to find an image across the entire virtual desktop.
    Note: pyautgui.locateOnScreen defaults to primary monitor.
    We force a full screenshot here to try and catch secondary monitors.
    """
    try:
        # Take a screenshot of all monitors combined
        # Requires that your OS maps them correctly in the virtual space
        screenshot = pyautogui.screenshot()

        # Search inside that screenshot
        location = pyautogui.locate(image_path, screenshot, confidence=confidence)

        if location:
            # If found, locate returns coordinates relative to the screenshot (0,0)
            # We need to ensure we click the right spot on the actual screen
            center = pyautogui.center(location)
            return center
    except Exception as e:
        print(f"Monitor search error: {e}")
    return None


def find_and_click_image(image_path, retries=1):
    """
    Smarter image finder with retries that checks all monitors.
    """
    print(f"Searching for {image_path}...")
    for i in range(retries):
        try:
            # Attempt to find center using our custom all-monitor search
            center = search_all_monitors(image_path, confidence=0.8)

            if center:
                print(f"Found at: {center}")
                pyautogui.doubleClick(center)
                return True
        except Exception:
            pass
        sleep(0.5)  # Wait a bit before retry

    print("Image not found.")
    return False


def listen():
    """
    Listens for input and filters out the bot's own voice.
    """
    try:
        with mic as source:
            print("Listening...")
            audio = r.listen(source, timeout=5, phrase_time_limit=5)

        text = r.recognize_google(audio).lower().strip()

        if text == last_spoken or last_spoken in text:
            print(f"Ignored self-speech: '{text}'")
            return None

        print(f"Heard: '{text}'")
        return text

    except sr.WaitTimeoutError:
        return None
    except sr.UnknownValueError:
        return None
    except sr.RequestError:
        speak("I am having trouble connecting to Google services.")
        return None


def focus_discord():
    """
    Helper function to safely find and focus Discord.
    """
    if is_process_running("update.exe"):
        try:
            # FIX: Changed "discord.exe" to "Discord" because window titles rarely have .exe
            windows = pyautogui.getWindowsWithTitle("Discord")
            if windows:
                # Find the first visible window that actually matches
                for win in windows:
                    if "Discord" in win.title and win.visible:
                        win.activate()
                        return True
            else:
                print("Discord process is running, but no window found (maybe minimized to tray?)")
        except Exception as e:
            print(f"Could not focus Discord: {e}")
    return False


def open_app_smart(app_name):
    """
    Tries to find image, falls back to Windows Search if failing.
    """
    speak(f"Opening {app_name}")

    # Minimize windows to see desktop
    pydirectinput.click(1000, 1000)
    pyautogui.hotkey('win', 'd')
    sleep(0.5)

    # Check if we have a known image for this app
    if app_name in APP_MAP:
        if find_and_click_image(APP_MAP[app_name], retries=3):
            # If the user opened Discord specifically, ensure it is focused
            if app_name == "discord":
                sleep(1)  # Give it a second to pop up
                focus_discord()
            return

    # Fallback: Use Windows Search if image fails or app not in list
    speak(f"Couldn't find the icon for {app_name}, searching instead.")
    pyautogui.press('win')
    sleep(0.2)
    write(app_name)
    sleep(0.5)
    press('enter')

    if app_name == "discord":
        sleep(2)
        focus_discord()


def is_process_running(process_name):
    """
    Checks if a specific process (exe) is currently running in Windows.
    """
    for proc in psutil.process_iter(['name']):
        try:
            if process_name.lower() in proc.info['name'].lower():
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass
    return False


# --- MAIN LOOP ---

speak("System Online. Say Command to start.")

while not QUIT:
    text = listen()

    if text and "command" in text:
        speak("What can I do?")
        cmd = listen()

        if not cmd:
            speak("I didn't hear a command.")
            continue

        if "quit" in cmd:
            speak("Shutting down.")
            QUIT = True

        elif "hello" in cmd:
            speak("Hi there! Ready to work.")

        elif "time" in cmd:
            now = datetime.now().strftime('%I:%M %p')
            speak(f"It is currently {now}")

        elif "joke" in cmd:
            speak("Why do python programmers wear glasses? Because they don't c sharp.")

        elif "open" in cmd:
            app_name = cmd.replace("open", "").strip()
            if app_name:
                open_app_smart(app_name)
            else:
                speak("Open what?")

        elif "search" in cmd:
            query = cmd.replace("search", "").replace("for", "").strip()
            if query:
                speak(f"Searching for {query}")
                pyautogui.press('win')
                sleep(0.2)
                write(query)
                press('enter')
            else:
                speak("What should I search for?")

        elif "leave game" in cmd and is_process_running("RobloxPlayerBeta.exe"):
            # Safely try to find Roblox window
            wins = pyautogui.getWindowsWithTitle("Roblox")
            if wins:
                wins[0].activate()
                sleep(0.5)
                press("escape")
                press("l")
                press("enter")
            else:
                speak("Roblox process is running but I can't find the window.")

        elif "join game" in cmd:
            game_name = cmd.replace("join game", "").strip()
            if not game_name:
                speak("Which game?")
                game_name = listen()

            if game_name:
                speak(f"Attempting to join {game_name}")
                pyautogui.hotkey('win', 'd')
                sleep(.5)
                # Uses the new multi-monitor capable search
                if find_and_click_image('roblox.png', retries=3):
                    sleep(6)
                    pydirectinput.moveTo(960, 11)
                    pydirectinput.click(959, 10)
                    write(game_name)
                    press('enter')
                    sleep(0.5)
                    pydirectinput.moveTo(290, 270)
                    pydirectinput.click(289, 269)
                    sleep(0.5)
                    pydirectinput.moveTo(880, 230)
                    pydirectinput.click(879, 229)
                    speak("Join game successful.")

                    # FIX: Safely focus Discord after joining
                    if is_process_running("discord.exe"):
                        sleep(1)
                        focus_discord()

        elif "i don't know" in cmd:
            speak("commands you can say. quit, open app, join game, leave game, search, joke, time, and hello.")