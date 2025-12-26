# Project 4 - Video Frame Processing & Vimeo Integration

A Python application that processes video production files (Baselight and Xytech workorders), manages frame data in MongoDB, generates thumbnails with frame ranges, and uploads video clips to Vimeo.

## Features

- **File Parsing**: Parse Baselight export files and Xytech workorder files
- **Path Management**: Convert Baselight paths to /hpsans/ directory structure
- **Frame Range Consolidation**: Intelligently group consecutive frames into ranges
- **MongoDB Integration**: Store and query frame data with duplicate prevention
- **Timecode Conversion**: Convert frame numbers to industry-standard timecode format (HH:MM:SS:FF)
- **Thumbnail Generation**: Create 96x74 thumbnail images at specific frames using FFmpeg
- **Excel Export**: Generate formatted spreadsheets with embedded thumbnails
- **Vimeo Upload**: Automatically extract video clips with 2-second handles and upload to Vimeo
- **Metadata Export**: Export Vimeo video metadata to CSV format

## Prerequisites

- Python 3.7+
- MongoDB (running locally on default port 27017)
- FFmpeg (for video processing)
- Vimeo API credentials (token, key, secret)

## Installation

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd Project4
   ```

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```
   
   Required packages:
   - pandas
   - ffmpeg-python
   - xlsxwriter
   - pymongo
   - vimeo

3. **Install FFmpeg** (if not already installed)
   ```bash
   # Ubuntu/Debian
   sudo apt-get install ffmpeg
   
   # macOS
   brew install ffmpeg
   ```

4. **Start MongoDB**
   ```bash
   # Make sure MongoDB is running on localhost:27017
   sudo systemctl start mongod  # Linux
   brew services start mongodb-community  # macOS
   ```

## Configuration

Create a `.env` file in the project root with your API credentials:

```env
VIMEO_TOKEN=your_token_here
VIMEO_KEY=your_key_here
VIMEO_SECRET=your_secret_here
MONGODB_URI=mongodb://localhost:27017/
```

> **Note**: Never commit your `.env` file to version control!

## Usage

The application uses argparse for command-line interface:

### Parse and Store Baselight Files
```bash
python main.py --baselight Baselight_export_fall2025.txt --verbose
```

### Parse and Store Xytech Workorder Files
```bash
python main.py --xytech Xytech_fall2025.txt --verbose
```

### Process a Video File
```bash
python main.py --process /path/to/video.mp4 --verbose
```

### Generate Complete Workflow (Excel + Vimeo)
```bash
# First, parse both input files
python main.py --baselight Baselight_export_fall2025.txt --xytech Xytech_fall2025.txt

# Then process the video and export
python main.py --process /path/to/video.mp4 --output vimeoInfo.csv --verbose
```

### Command-Line Arguments

| Argument | Description |
|----------|-------------|
| `--verbose` | Enable detailed output logging |
| `--baselight FILE` | Parse and store Baselight export file |
| `--xytech FILE` | Parse and store Xytech workorder file |
| `--process FILE` | Process video file and generate frame ranges |
| `--output FILE` | Export Vimeo metadata to CSV file |

## Output Files

The application generates the following outputs:

- `output.xlsx` - Excel spreadsheet with frame ranges, timecodes, and thumbnails
- `vimeoInfo.csv` - CSV file with Vimeo video metadata
- `thumbnails/` - Directory containing generated thumbnail images (96x74 PNG)
- `vimeoHandles/` - Directory containing extracted video clips for Vimeo upload

## Project Structure

```
Project4/
├── main.py                              # Main application
├── README.md                            # This file
├── .gitignore                           # Git ignore rules
├── .env                                 # Environment variables (not tracked)
├── requirements.txt                     # Python dependencies (create this)
├── Baselight_export_fall2025.txt        # Sample Baselight input
├── Xytech_fall2025.txt                  # Sample Xytech input
├── thumbnails/                          # Generated thumbnails (ignored)
├── vimeoHandles/                        # Generated video clips (ignored)
├── output.xlsx                          # Generated Excel file (ignored)
└── vimeoInfo.csv                        # Generated CSV file (ignored)
```

## How It Works

1. **Input Parsing**: Reads Baselight and Xytech files to extract frame data and file paths
2. **Path Conversion**: Maps Baselight paths to corresponding /hpsans/ locations
3. **Frame Consolidation**: Groups consecutive frames into compact ranges
4. **Database Storage**: Stores data in MongoDB with duplicate checking
5. **Video Processing**: Queries database for specific keywords (e.g., "Planeshifter")
6. **Handle Calculation**: Creates 2-second handles (48 frames at 24fps) before and after each frame
7. **Thumbnail Generation**: Uses FFmpeg to extract and scale frame images
8. **Excel Output**: Creates formatted spreadsheet with all data and embedded images
9. **Vimeo Upload**: Extracts video clips and uploads to Vimeo with metadata
10. **CSV Export**: Retrieves and exports Vimeo video information

## Database Schema

### Baselight Collection
```javascript
{
  "Folder": "/path/to/baselight/folder",
  "Frames": [100, 101, 102, ...]
}
```

### Xytech Collection
```javascript
{
  "Workorder": "12345",
  "Location": "/hpsans/path/to/folder"
}
```

## Notes

- The application assumes 24 fps for all timecode calculations
- Thumbnails are scaled to 96x74 pixels
- Video clips include 2-second handles before and after each frame
- MongoDB indexes prevent duplicate entries
- Vimeo API has rate limits - be mindful of upload frequency

## Author

Alfredo Catzin

## Version

1.0 (November 20, 2025)
