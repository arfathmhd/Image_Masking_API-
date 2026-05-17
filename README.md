# Image Masking API — FastAPI & Pillow

A robust, modern FastAPI web service that provides rest endpoints to apply various transparency masks to images using Pillow (PIL).

## Features

- **Background Masking**: Replace pixels within a specified threshold of a target `[R, G, B]` color with full transparency.
- **Circular Masking**: Apply a circular window mask, keeping everything inside the circle and making everything outside transparent.
- **Polygon Masking**: Apply a polygonal window mask, keeping everything inside the custom polygon region and making everything outside transparent.
- **Custom Image Masking**: Supply a custom binary mask image of identical dimensions. White pixels (`255` or custom grayscale value) are kept, and black pixels (`0`) become transparent.

---

## Installation & Setup

1. **Activate Virtual Environment** (if not already done):
   ```bash
   source venv/bin/activate
   ```

2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the Server**:
   ```bash
   uvicorn main:app --reload
   ```
   The API will be available at `http://127.0.0.1:8000`. You can access the interactive Swagger documentation at `http://127.0.0.1:8000/docs`.

---

## API Endpoints

All endpoints return a `image/png` response representing the resulting transparent-masked image.

### 1. Replace Background Color with Transparency
* **Endpoint**: `POST /image/mask/background`
* **Content-Type**: `multipart/form-data`
* **Parameters**:
  - `file`: The input image file.
  - `threshold` (Integer): Tolerance range (0 to 255) for color matching.
  - `color` (String): A JSON array representing the target `[R, G, B]` color (e.g., `"[255, 255, 255]"`).
* **Example Usage (cURL)**:
  ```bash
  curl -X POST "http://127.0.0.1:8000/image/mask/background" \
    -F "file=@input.png" \
    -F "threshold=30" \
    -F "color=[255,255,255]" \
    -o output_bg.png
  ```

### 2. Apply Circular Mask
* **Endpoint**: `POST /image/mask/circle`
* **Content-Type**: `multipart/form-data`
* **Parameters**:
  - `file`: The input image file.
  - `cx` (Integer): The X coordinate of the circle's center.
  - `cy` (Integer): The Y coordinate of the circle's center.
  - `radius` (Integer): The radius of the circular mask.
* **Example Usage (cURL)**:
  ```bash
  curl -X POST "http://127.0.0.1:8000/image/mask/circle" \
    -F "file=@input.png" \
    -F "cx=150" \
    -F "cy=150" \
    -F "radius=100" \
    -o output_circle.png
  ```

### 3. Apply Polygon Mask
* **Endpoint**: `POST /image/mask/polygon`
* **Content-Type**: `multipart/form-data`
* **Parameters**:
  - `file`: The input image file.
  - `points` (String): A JSON array of coordinate pairs representing the polygon vertices (e.g., `"[[50,50],[250,50],[150,250]]"`).
* **Example Usage (cURL)**:
  ```bash
  curl -X POST "http://127.0.0.1:8000/image/mask/polygon" \
    -F "file=@input.png" \
    -F "points=[[50,50],[250,50],[150,250]]" \
    -o output_polygon.png
  ```

### 4. Apply Custom Binary Mask Image
* **Endpoint**: `POST /image/mask/custom`
* **Content-Type**: `multipart/form-data`
* **Parameters**:
  - `file`: The input image file.
  - `mask_file`: The binary mask image file. **Note: Must have identical dimensions (width and height) as the input image.** White pixels keep original colors, while black pixels become transparent.
* **Example Usage (cURL)**:
  ```bash
  curl -X POST "http://127.0.0.1:8000/image/mask/custom" \
    -F "file=@input.png" \
    -F "mask_file=@mask.png" \
    -o output_custom.png
  ```

---

## Validation & Error Handling

- **Image Loading**: Returns HTTP `400 Bad Request` if the uploaded files are not valid images.
- **Grayscale/Custom Mask Dimension Match**: Validates if the custom mask has identical width and height as the target image. If they differ, returns HTTP `422 Unprocessable Entity` with a clear mismatch message.
- **Form Formats**: Automatically validates integer bounds and color array formats (returning `422 Unprocessable Entity` on invalid structures).
