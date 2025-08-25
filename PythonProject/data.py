import requests
import json
import pandas as pd
from googleapiclient.discovery import build
from collections import Counter
from wordcloud import WordCloud
import matplotlib.pyplot as plt
from docx import Document
from datetime import datetime

# YouTube API Setup (Replace with your API Key)
API_KEY = "YOUR_YOUTUBE_API_KEY"
youtube = build('youtube', 'v3', developerKey=API_KEY)


# Function to get channel details
def get_channel_data(channel_id):
    request = youtube.channels().list(
        part="snippet,statistics",
        id=channel_id
    )
    response = request.execute()

    if "items" in response:
        channel = response["items"][0]
        return {
            "Channel Name": channel["snippet"]["title"],
            "Subscribers": int(channel["statistics"]["subscriberCount"]),
            "Total Views": int(channel["statistics"]["viewCount"]),
            "Total Videos": int(channel["statistics"]["videoCount"]),
            "Description": channel["snippet"]["description"]
        }
    return None


# Function to get videos from a channel within a time span
def get_channel_videos(channel_id, start_date="2018-01-01T00:00:00Z", end_date="2025-12-31T23:59:59Z"):
    request = youtube.search().list(
        part="snippet",
        channelId=channel_id,
        maxResults=50,
        order="date",
        publishedAfter=start_date,
        publishedBefore=end_date
    )
    response = request.execute()
    videos = []
    for item in response["items"]:
        videos.append({
            "Title": item["snippet"]["title"],
            "Published Date": item["snippet"]["publishedAt"],
            "Video ID": item["id"]["videoId"],
            "Description": item["snippet"]["description"]
        })
    return videos


# Function to extract trending topics using NLP
def extract_trending_topics(videos):
    text_data = " ".join([v["Title"] + " " + v["Description"] for v in videos])
    words = text_data.split()
    common_words = Counter(words).most_common(20)
    return common_words


# Save report to document
def save_report(channels_data, filename="YouTube_Report.docx"):
    doc = Document()
    doc.add_heading("YouTube Trends Analysis Report", level=1)

    for channel in channels_data:
        doc.add_heading(channel["Channel Name"], level=2)
        doc.add_paragraph(f"Subscribers: {channel['Subscribers']}")
        doc.add_paragraph(f"Total Views: {channel['Total Views']}")
        doc.add_paragraph(f"Total Videos: {channel['Total Videos']}")
        doc.add_paragraph("Trending Topics:")
        for topic, count in channel["Trending Topics"]:
            doc.add_paragraph(f"- {topic} ({count} times)")

    doc.save(filename)
    print(f"Report saved as {filename}")


# Main Execution
channel_ids = ["UC_x5XG1OV2P6uZZ5FSM9Ttw"]  # Replace with actual channels
channels_data = []
for cid in channel_ids:
    channel_info = get_channel_data(cid)
    if channel_info:
        videos = get_channel_videos(cid)
        trending_topics = extract_trending_topics(videos)
        channel_info["Trending Topics"] = trending_topics
        channels_data.append(channel_info)

# Save report
overall_filename = "YouTube_Report.docx"
save_report(channels_data, overall_filename)
