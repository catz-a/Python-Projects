'''
Program name: main.py
Programmer Name: Alfredo Catzin
Date: 11/20/2025
Version: 1.0
Description: Revisit project 1;
Argparse
Read DB
Time code work from video and marks
XLS output/Correct XLS info location/frame ranges/TC ranges/thumbnail
Vimeo Upload
CSV export of Vimeo info
'''

import argparse
import pandas as pd
import ffmpeg
import xlsxwriter
import csv
import pymongo
import vimeo
import os 
from dotenv import load_dotenv
from pathlib import Path

#load env variables from .env file
load_dotenv()

#MongoDB connection
myClient = pymongo.MongoClient(os.getenv('MONGODB_URI', 'mongodb://localhost:27017/'))
catzDB = myClient['crucible']

#vimeo API connection
client = vimeo.VimeoClient (
    token=os.getenv('VIMEO_TOKEN'),
    key=os.getenv('VIMEO_KEY'),
    secret=os.getenv('VIMEO_SECRET')
)

#argparse declaration
parser = argparse.ArgumentParser(description='Adding argparse to project 1 to utilize argparse via CLI')
parser.add_argument('--verbose', action='store_true', help='verbose command')
parser.add_argument('--baselight', metavar='FILE', help='baselight file input command')
parser.add_argument('--xytech', metavar='FILE', help='xytech file input command')
parser.add_argument('--process', metavar='FILE', help='video file input command')
parser.add_argument('--output', metavar='FILE', help='Export info to csv file')
args = parser.parse_args()

def parseFile(path):
    '''
    Uses argparse to parse a file provided in the CLI with commands --baselight or --xytech
    param (str) path: path name of file to be parsed
    returns (list, list): baselightPath, framesList for baselight files
    returns (str, list): workOrder, locationList for xytech files
    returns: 2 empty lists otherwise
    '''
    fileName = Path(path).name.lower()
    baselightPath = [] #baselight paths
    framesList = [] #list of accompanying frames
    workOrder = '' #xytech workorder number
    locationList = [] #xytech file path locations

    with open(path) as inputFile:
        if 'baselight' in fileName:
            for line in inputFile:
                line = line.strip().split(' ')
                baselightPath.append(line[0]) #baselight path
                framesList.append(line[1 : ]) #list of accompanying frames
            return baselightPath, framesList #return 
        
        if 'xytech' in fileName:
            for line in inputFile:
                line = line.strip()
                if 'xytech workorder' in line.lower():
                    line = line.split(' ')
                    workOrder = line[2] #only need work order number not whole line
                    # workOrderList.append(workOrder)
                    # print(workOrder)
                if '/hpsans' in line:
                    locationList.append(line)
            return workOrder, locationList
        else:
            return [], [] #so the interpreter stops yelling at me, return 2 empty lists as default


def updatedPath(oldPath, newPath):
    '''
    Update Baselight file paths to use the corresponding /hpsans/ paths
    :param (list) oldPath: Baselight path
    :param (list) newPath: hpsans path
    returns (list): updated file paths with /hpsans/ directory structure corresponding to Baselight paths
    '''
    hpsansPath = [] #new filepath w updated location
    tempBaselight = []
    for line in oldPath:
        line = line.split('/')
        tempPath = '/'.join(line[2: ]) #removes baselight from file path name
        tempBaselight.append(tempPath)
    for line in tempBaselight:
        for index in newPath:
            if line in index:
                hpsansPath.append(index)
    if args.verbose:
        print(f'Updated {len(hpsansPath)} file paths: {hpsansPath}')
    return hpsansPath # returns updated file path with /hpsans/


def pathWithFrames(path, frames):
    '''
    Sorts the frames and creates ranges where necessary with their associated file paths
    :param (list) path: File path of corresponding frames
    :param (list) frames: Accompanying frames 
    returns (list) results: Formatted strings combining each pair with its frame range(s)
    '''
    results = []
    for line in range(len(frames)):
        pathAndRange = ''
        prev, startRange = 0, 0
        for frame in frames[line]:
            # print(hpsansPath[line], frame)
            if prev == 0: #very first frame
                prev, startRange = frame, frame
            elif int(frame) == int(prev) + 1:
                prev = frame
            else: #single frame
                if startRange == prev:
                    pathAndRange = f'{path[line]} {startRange}'
                    # print(pathAndRange)
                    results.append(pathAndRange)
                else:
                    pathAndRange = f'{path[line]} {startRange}-{prev}'
                    # print(pathAndRange)
                    results.append(pathAndRange)
                startRange = frame
                prev = frame
        if startRange == prev:
            pathAndRange = f'{path[line]} {startRange}'
            # print(pathAndRange)
            results.append(pathAndRange)
        else:
            pathAndRange = f'{path[line]} {startRange}-{prev}'
            # print(pathAndRange)
            results.append(pathAndRange)
    if args.verbose:
        print(f'Updated paths with frames: {results}')
    return results # return ranges of each frame


def insertDB(filePath, col1, col2):
    '''
    Parses a file and inserts it into one of two collections depending on if its a baselight file or xytech file
    :param (str) filePath: File path of data to be inserted into DB
    :param (list) col1: 1st column of data
    :param (list) col2: 2nd column of data
    '''
    pathObj = Path(filePath).name.lower()
    # print(pathObj)
    if 'baselight' in pathObj:
        myCol = catzDB['Baselight']
        col = {'Folder': col1, 'Frames': col2}
        uniqueIndex = [('Folder', 1), ('Frames', 1)]
    elif 'xytech' in pathObj:
        myCol = catzDB['Xytech']
        col = {'Workorder': col1, 'Location': col2}
        uniqueIndex = [('Location', 1)]
    
    df = pd.DataFrame(col)
    # print(df)
    records = df.to_dict('records')
    # print(records)
    myCol.create_index(uniqueIndex, unique=True) #create index to check for duplicates before adding to DB
    try:
        myCol.insert_many(records)
    except Exception:
        print('Skipped duplicates')

    if args.verbose:
        print(f'{len(records)} records have been added to collection: {myCol.name}')

def frames2Timecode(frame, fps=24):
    '''
    Helper method to calculate a single frame into timecode at 24 fps
    :param (int) frame: Frame to be converted to timecode
    :param (int) fps: number of frames that quantifies one second of frames
    returns (str) timecode: timecode in the format 'HH:MM:SS:FF'
    '''
    frames = int(frame % fps)
    totalSeconds = frame // fps
    seconds = totalSeconds % 60
    minutes = (totalSeconds // 60) % 60
    hours = (totalSeconds // 60 // 60)
    return f'{hours:02}:{minutes:02}:{seconds:02}:{frames:02}' #returns timecode in format 00:00:00:00


def createRange(hpsansList, frames, fps=24):
    '''
    Helper method to generate frame ranges with handles and timecode conversions for video processing
    :param (list) hpsansList: Updated list of path names
    :param (list) frames: Corresponding frame ranges
    :param (int) fps: 1 second of frames
    returns (list) returnFrames: List of dictionaries each containing
    1. 'Location'
    2. 'Frame Range'
    3. 'Timecode Range'
    4. 'Original Frame'
    '''
    returnFrames = []
    for path in range(len(hpsansList)):
        for frame in frames[path]:
            frame = int(frame)
            minRange = frame - (fps * 2)
            startTimecode = frames2Timecode(minRange)
            maxRange = frame + (fps * 2)
            endTimecode = frames2Timecode(maxRange)
            # print(f'Path and frame range: {hpsansList[path]} {minRange}-{maxRange}')
            retval = { #dictionary to connect each field to its respective path
                'Location': hpsansList[path],
                'Frame Range': f'{minRange}-{maxRange}',
                'Timecode Range': f'{startTimecode}-{endTimecode}',
                'Original Frame': frame
            }
            returnFrames.append(retval)
    # print(returnFrames)
    return returnFrames #returns a list of dicts


def processVideo(videoPath):
    '''
    Processes a given video using argparse via CLI to query the DB and generate frame/timecode ranges
    :param (str) videoPath: Video path for argparse command --process
    returns (list) frameRange: list of dictionaries for each mark/handle
    '''
    videoObj = Path(videoPath)
    videoName = videoObj.stem
    # print(f'Processing video: {videoName}')
    searchParam = 'Planeshifter'

    basedQuery = catzDB['Baselight'].find({'Folder': {'$regex': searchParam}}, {'_id': 0})
    dfBased = pd.DataFrame(basedQuery)
    basedFolder = dfBased['Folder'].tolist()
    basedFrames = dfBased['Frames'].tolist()
    # basedFrames = basedFrames
    # print(basedFolder)
    
    xyQuery = catzDB['Xytech'].find({'Location': {'$regex': searchParam}}, {'_id': 0})
    dfXytech = pd.DataFrame(xyQuery)
    xytechLocation = dfXytech['Location'].tolist()
    # print(xytechLocation)

    newPath = updatedPath(basedFolder, xytechLocation)
    # print(newPath)
    hpsans = pathWithFrames(newPath, basedFrames)
    # print(hpsans)
    frameRange = createRange(newPath, basedFrames)
    # print(frameRange)

    if args.verbose:
        print(f'Processed video: {videoName}\nPath with frames: {hpsans}\nFrame ranges for video: {frameRange}')
    return frameRange #returns /hpsans/ path with corresponding frame ranges


def createThumbnail(video, frame):
    '''
    Helper method to create a single thumbnail via ffmpeg
    :param (str) video: Video which will be processed for thumbnail creation
    :param (int) frame: Specific frame of thumbnail
    returns (str) outputFile: Path to the generated thumbnail file in thumbnails/thumbnails_{frame}.png
    '''
    timestamp = frame / 24
    outputFile = f'thumbnails/thumbnail_{frame}.png'
    (
        ffmpeg
        .input(video, ss=timestamp)
        .filter('scale', 96, 74)
        .output(outputFile, vframes=1, update=1)
        .overwrite_output()
        .global_args('-hide_banner')
        .run()
    )
    if args.verbose: 
        print(f'Successfully created thumbnail image named: {outputFile}')
    return outputFile #returns a 96x74 thumbnail


def createXLS(dict, video):
    '''
    Writes to an XLS file to display Locations, Frame range, Timecode range, and thumbnail for each mark/handles
    :param (list) dict: dict containing all pertinent info mentioned above
    :param (str) video: Video to be processed for XLS writing
    '''
    Path('thumbnails').mkdir(exist_ok=True)
    for entry in dict: 
        frame = entry['Original Frame']
        thumbnailPath = createThumbnail(video, frame) #call createThumbnail on each set of handles
        entry['Thumbnail'] = thumbnailPath 

    workbook = xlsxwriter.Workbook('output.xlsx')
    worksheet = workbook.add_worksheet()
    cellFormat = workbook.add_format()
    cellFormat.set_align('vcenter')
    worksheet.set_column(0, 0, 75) #set width for location
    worksheet.set_column(1, 1, 12) #set width for frame range
    worksheet.set_column(2, 2, 25) #set width for timecode ranges
    worksheet.set_column(3, 3, 13) #set width for thumbnails

    headers = ['Location', 'Frame Range', 'Timecode Range', 'Thumbnail']
    worksheet.write_row(0, 0, headers, cellFormat)

    for i in range(len(dict)):
        row = i + 1
        worksheet.set_row(row, 56) #set height for data rows only
        worksheet.write(row, 0, dict[i]['Location'], cellFormat)
        worksheet.write(row, 1, dict[i]['Frame Range'], cellFormat)
        worksheet.write(row, 2, dict[i]['Timecode Range'], cellFormat)
        worksheet.insert_image(row, 3, dict[i]['Thumbnail'])
    workbook.close()
    if args.verbose:
        print(f'Successfully inserted {len(dict)} into output.xlsx')


def renderVimeo(dict, video):
    '''
    Method to upload videos to vimeo account using vimeo API. Uses ffmpeg to extract video clip from 2 sec 
    before and 2 sec after the frame.
    :param (list) dict: Dict containing all pertinent information
    :param (str) video: Video to be processed for vimeo upload
    '''
    Path('vimeoHandles').mkdir(exist_ok=True)
    for shot in dict:
        timecode = shot['Frame Range'].split('-')
        startFrame = int(timecode[0]) // 24.0
        endFrame = int(timecode[1]) // 24.0
        duration = endFrame - startFrame
        outputFile = f'vimeoHandles/shot_{startFrame}-{endFrame}.mp4'
        # print(startFrame, endFrame)
        (
            ffmpeg
            .input(video, ss=startFrame)
            .output(outputFile, t=duration)
            .global_args('-hide_banner')
            .overwrite_output()
            .run()
        )
        file_name = f'/home/catz/workspace/Python/C467Projects/Project4/vimeoHandles/shot_{startFrame}-{endFrame}.mp4'
        uri = client.upload(file_name, data ={
            'name': f'shot_{startFrame}-{endFrame}.mp4',
            'description': f'Rendering shots 2 seconds before and after frame {shot['Original Frame']}'
        })
        if args.verbose:
            print(f'Video uploaded Successfully: {len(uri)}')


def vimeoInfoCSV():
    '''
    Method to create and write to a CSV file with metadata regarding vimeo account videos using the vimeo API to extract
    data
    '''
    response = client.get('/me/videos')
    video_data = response.json()
    total_videos = video_data.get('total')
    videos = video_data.get('data', [])
    # print(f"Successfully retrieved {len(videos)} videos (Total on account: {total_videos}).")

    with open('vimeoInfo.csv', mode='w', newline='') as csvFile:
        writer = csv.writer(csvFile)
        for video in videos:
            writer.writerow([
                f'Title: {video.get('name')}', 
                f' URI: {video.get('uri')}', 
                f' Public Link: {video.get('link')}', 
                f' Status: {video.get('status')}'
                ])
            
    if args.verbose:
        print(f'Successfully exported {len(videos)} videos to CSV file.')


#argparse calls
if args.baselight:
    baselightPath, framesList = parseFile(args.baselight)
    insertDB(args.baselight, baselightPath, framesList)

if args.xytech:
    workOrder, locationList = parseFile(args.xytech)
    insertDB(args.xytech, workOrder, locationList)

groot = None
if args.process:
    groot = processVideo(args.process)

if args.output:
    # createXLS(groot, args.process)
    # renderVimeo(groot, args.process)
    vimeoInfoCSV()

