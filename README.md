# PixelCut Studio

A polished local background-removal workspace built with Streamlit, Pillow and rembg.

## Features
- AI background removal with U²-Net, U²-Netp and ISNet general models
- Multiple uploads and batch ZIP export
- Transparent PNG preview
- Solid colour, blurred original, or custom image backgrounds
- Edge smoothing and optional soft shadow
- Resolution control and progress feedback

## Screenshots

Background removal on a color-detection image:

![PixelCut Studio removing the background from a color-detection image](assets/pixelcut-studio-color-detection.png)

Original image and transparent result:

![Original portrait beside its transparent background-removal result](assets/pixelcut-studio-transparent-result.png)

## Run in VS Code (Windows)

1. Extract this ZIP and open the `PixelCut_Studio` folder in VS Code.
2. Install Python 3.10 or 3.11.
3. Open Terminal in VS Code and create a virtual environment:

   ```powershell
   py -3.11 -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

4. Install packages:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

5. Start the app:

   ```powershell
   streamlit run app.py
   ```

6. Open the local URL shown in the terminal (normally http://localhost:8501).

## First run
The first processing run downloads AI model weights. This may take a few minutes depending on your internet connection. Later runs reuse the cached model.

## Notes
- Best results depend on image quality, subject/background contrast and model selection.
- Large images can use significant RAM. Lower the processing resolution if processing fails.
- Transparent results should be downloaded as PNG. JPG does not support transparency.
- This is a local development app; it does not include hosted deployment or user authentication.

## Reference
The upload → AI remove → transparent preview → download workflow is inspired by [tyler-simons/BackgroundRemoval](https://github.com/tyler-simons/BackgroundRemoval). This project is an independent implementation with additional editing and batch features.
