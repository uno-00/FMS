from PIL import Image

# Load your PNG logo
img = Image.open("FMS.png")

# Save as FMS.ico
img.save("FMS.ico", format='ICO', sizes=[(64, 64), (32, 32), (16, 16)])

print("✅ Icon created successfully: FMS.ico")
