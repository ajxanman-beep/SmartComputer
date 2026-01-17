import pyautogui

def findImage(image_path):
    print(f"Searching for {image_path}...")

    try:
        # 'confidence' requires the opencv-python library.
        # 0.9 means it needs to be a 90% match.
        location = pyautogui.locateOnScreen(image_path, confidence=0.9)

        if location:
            # Get the center coordinates of the found image
            center = pyautogui.center(location)
            print(f"Found it at: {center}")

            return True, center
        else:
            print("Image not found on screen.")

    except Exception as e:
        print(f"An error occurred: {e}")
