# Figma to HTML Converter

This project converts a specific Figma design file into a single, static HTML/CSS file.

## How to Run

1.  **Install Dependencies:**
    You only need the `requests` library.
    ```bash
    pip install requests
    ```

2.  **Set Your Figma Token:**
    You must set your Figma Personal Access Token as an environment variable. **Do not paste your token into the code.**

    **On Windows (PowerShell):**
    ```powershell
    $env:FIGMA_TOKEN="figd_YOUR_SECRET_TOKEN_HERE"
    ```
    **On Mac/Linux:**
    ```bash
    export FIGMA_TOKEN="figd_YOUR_SECRET_TOKEN_HERE"
    ```

3.  **Run the Script:**
    In the same terminal where you set your token, run the script:
    ```bash
    python main.py
    ```

4.  **View the Output:**
    The script will create an `output.html` file in the same directory. Open this file in your browser to see the result.
## Known Limitations

This script was built to convert one specific mock and has several limitations:

* **No Image Exports:** It does not handle `VECTOR`, `IMAGE`, `ELLIPSE`, or other shape types. It will not export them as SVGs or images.
* **No Effects:** It does not parse the `effects` property, so `box-shadow` or layer blurs will not be rendered.
* **Basic Fills:** It only handles `SOLID` and `GRADIENT_LINEAR` fills. It does not support radial gradients, image fills, etc.
* **Basic Strokes:** It only handles the first solid `stroke` (border) and does not support dashed lines or complex border styles.
