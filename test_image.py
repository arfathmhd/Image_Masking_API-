from PIL import Image, ImageDraw

# 1. Create Main Test Image (A bright Blue square on a solid White background)
# (Dimensions: 400x400)
img = Image.new('RGB', (400, 400), color=(255, 255, 255)) # White background
draw = ImageDraw.Draw(img)
draw.rectangle([100, 100, 300, 300], fill=(0, 0, 255))    # Blue square
img.save('test_image.png')
print("Created test_image.png")

# 2. Create a Custom Binary Mask Image (For your 4th Endpoint)
# (A white triangle on a black background)
mask = Image.new('L', (400, 400), color=0) # Black background (transparent)
draw_mask = ImageDraw.Draw(mask)
draw_mask.polygon([(200, 50), (350, 350), (50, 350)], fill=255) # White triangle (keep)
mask.save('test_mask.png')
print("Created test_mask.png")