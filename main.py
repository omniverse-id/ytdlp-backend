from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import utils
import models
import logging
import os

app = FastAPI()

# Logging
logger = logging.getLogger("api")

# Konfigurasi CORS
# Ini PENTING agar frontend (React, dll) bisa akses API ini
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Izinkan semua (atau ganti dg domain frontend lo)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Video Info API is running. Use /api/info"}

@app.get("/api/info")
async def get_info(url: str = Query(..., min_length=10, description="URL video yang akan di-fetch")):
    
    # Gunakan fungsi validasi dari utils.py
    if not utils.validate_url(url):
        raise HTTPException(status_code=400, detail="Invalid or unsupported URL provided.")
    
    try:
        # Panggil fungsi get_video_info dari utils.py
        video_info, formats = utils.get_video_info(url)
        
        # Kembalikan hasil sebagai JSON
        return {
            "info": video_info.to_dict(),
            "formats": formats
        }
    except Exception as e:
        logger.error(f"Failed to fetch info for {url}: {e}")
        # Kembalikan error dari yt-dlp ke client
        raise HTTPException(status_code=500, detail=f"Failed to fetch video info: {str(e)}")

# Baris ini HANYA untuk tes lokal, Vercel tidak akan menggunakannya
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)