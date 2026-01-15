"""
TrendScout AI - TikTok Scraper Service
CTO & Lead Architect: Production-ready Apify integration for TikTok data ingestion

This module implements the Level 1 Ingestion layer using Apify's clockworks/tiktok-scraper.
Handles GraphQL search logic and provides robust error handling for production deployment.
"""

import asyncio
import json
import time
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
import backoff
from apify_client import ApifyClient
from apify_client.errors import ApifyApiError

from config import settings
from math_engine import MathValidationError

# Configure logging
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


@dataclass
class TikTokVideo:
    """Structured representation of TikTok video data"""
    id: str
    url: str
    caption: str
    create_time: int
    author_username: str
    author_followers: int
    video_duration: int
    video_quality: str
    likes: int
    shares: int
    comments: int
    views: int
    hashtags: List[str] = field(default_factory=list)
    mentions: List[str] = field(default_factory=list)
    sound_id: str = ""
    sound_title: str = ""
    location: Optional[str] = None
    effect_ids: List[str] = field(default_factory=list)
    stickers: List[str] = field(default_factory=list)
    video_quality_score: float = 0.0
    
    @property
    def engagement_rate(self) -> float:
        """Calculate engagement rate: (likes + comments + shares) / views"""
        if self.views == 0:
            return 0.0
        return (self.likes + self.comments + self.shares) / self.views


@dataclass
class ScrapingJob:
    """Represents an active scraping job"""
    job_id: str
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    dataset_id: Optional[str] = None
    error_message: Optional[str] = None
    items_scraped: int = 0
    
    @property
    def is_completed(self) -> bool:
        return self.status in ["SUCCEEDED", "FAILED", "ABORTED", "TIMED_OUT"]
    
    @property
    def duration_seconds(self) -> Optional[float]:
        if self.completed_at:
            return (self.completed_at - self.created_at).total_seconds()
        return None


class ApifyManager:
    """
    Manages Apify integration for TikTok scraping operations.
    
    This class implements the Level 1 Ingestion layer and handles:
    - Authentication with Apify API
    - Running the clockworks/tiktok-scraper actor
    - GraphQL search logic for hashtag/trend discovery
    - Batch processing and rate limiting
    - Error handling and retry logic
    """
    
    def __init__(self):
        """Initialize Apify client and configuration"""
        self.client = ApifyClient(settings.APIFY_TOKEN)
        self.actor_id = settings.APIFY_TIKTOK_SCRAPER_ACTOR
        self.max_concurrent_jobs = settings.MAX_CONCURRENT_SCRAPERS
        self.rate_limit_rpm = settings.APIFY_RATE_LIMIT_RPM
        self._semaphore = asyncio.Semaphore(self.max_concurrent_jobs)
        self._rate_limit_delay = 60.0 / self.rate_limit_rpm  # seconds between requests
        self._last_request_time = 0.0
        
        logger.info(f"🚀 ApifyManager initialized with actor: {self.actor_id}")
        logger.info(f"📊 Rate limit: {self.rate_limit_rpm} RPM, Max concurrent: {self.max_concurrent_jobs}")
    
    def _rate_limit(self):
        """Implement rate limiting to respect Apify's rate limits"""
        current_time = time.time()
        time_since_last = current_time - self._last_request_time
        
        if time_since_last < self._rate_limit_delay:
            sleep_time = self._rate_limit_delay - time_since_last
            time.sleep(sleep_time)
        
        self._last_request_time = time.time()
    
    @backoff.on_exception(
        backoff.expo,
        ApifyApiError,
        max_tries=3,
        max_time=300,
        giveup=lambda e: e.status_code >= 400 and e.status_code < 500
    )
    def scrape_hashtag(self, hashtag: str, max_results: int = 100, 
                       sort_by: str = "engagement", timeframe: str = "all") -> List[TikTokVideo]:
        """
        Scrape TikTok videos by hashtag using GraphQL search logic.
        """
        # Validate inputs
        if not hashtag or not isinstance(hashtag, str):
            raise MathValidationError(f"Invalid hashtag: {hashtag}")
        
        hashtag = hashtag.strip().lstrip('#')  # Remove # if present
        
        if max_results <= 0 or max_results > 1000:
            raise MathValidationError(f"max_results must be between 1 and 1000: {max_results}")
        
        logger.info(f"🔍 Starting hashtag scrape for: #{hashtag}, max_results={max_results}")
        
        # Prepare GraphQL search input
        # UPDATED: Removed 'searchSection' integer to fix type error
        run_input = {
            "hashtags": [hashtag],
            "resultsPerPage": min(max_results, 50),
            "maxRequestRetries": 3,
            "maxResults": max_results,
            # "searchSection": "",  # Removed to rely on actor default
            "sortType": 1,  # 0 = relevance, 1 = engagement, 2 = recency
            "getAuthorStats": True,
            "getMusicInfo": True,
            "getHashtags": True,
            "getLocation": True,
            "removeDuplicateContent": True,
            "proxy": {"useApifyProxy": True},
            "timeoutMs": 60000,
            "maxCursorIterations": 10,
            "customMapFunction": """(object) => {
                return {
                    ...object,
                    scrapeTimestamp: new Date().toISOString()
                }
            }"""
        }
        
        try:
            self._rate_limit()
            
            # Start the actor run
            logger.info(f"🚀 Starting Apify actor: {self.actor_id}")
            run = self.client.actor(self.actor_id).call(run_input=run_input)
            
            logger.info(f"📊 Actor run started: {run['id']}")
            
            # Wait for completion and fetch results
            dataset_id = run["defaultDatasetId"]
            
            # Fetch all items from the dataset
            videos_data = []
            offset = 0
            limit = 1000
            
            while True:
                self._rate_limit()
                
                dataset_items = self.client.dataset(dataset_id).list_items(
                    offset=offset,
                    limit=limit,
                    clean=True
                )
                
                items = dataset_items.items
                if not items:
                    break
                
                videos_data.extend(items)
                offset += len(items)
                
                if len(videos_data) >= max_results:
                    break
            
            # Transform raw data to TikTokVideo objects
            videos = []
            for item in videos_data[:max_results]:
                try:
                    video = self._transform_apify_item_to_video(item)
                    videos.append(video)
                except Exception as e:
                    logger.warning(f"⚠️  Failed to transform video item: {e}")
                    continue
            
            logger.info(f"✅ Successfully scraped {len(videos)} videos for #{hashtag}")
            return videos
            
        except ApifyApiError as e:
            logger.error(f"❌ Apify API error: {e}")
            raise MathValidationError(f"Apify scraping failed: {str(e)}")
        except Exception as e:
            logger.error(f"❌ Unexpected error during scraping: {e}")
            raise MathValidationError(f"Scraping failed: {str(e)}")
    
    def scrape_trending(self, region: str = "US", max_results: int = 100) -> List[TikTokVideo]:
        """
        Scrape currently trending TikTok videos from a specific region.
        """
        logger.info(f"🔥 Scraping trending videos for region: {region}")
        
        run_input = {
            "resultsPerPage": min(max_results, 50),
            "maxRequestRetries": 3,
            "maxResults": max_results,
            "shouldScrapeTrending": True,
            "trendingRegion": region,
            "getAuthorStats": True,
            "getMusicInfo": True,
            "getHashtags": True,
            "removeDuplicateContent": True,
            "proxy": {"useApifyProxy": True},
            "timeoutMs": 60000,
            "maxCursorIterations": 10
        }
        
        try:
            self._rate_limit()
            
            run = self.client.actor(self.actor_id).call(run_input=run_input)
            dataset_id = run["defaultDatasetId"]
            
            # Fetch results
            dataset_items = self.client.dataset(dataset_id).list_items(clean=True)
            
            videos = []
            for item in dataset_items.items[:max_results]:
                try:
                    video = self._transform_apify_item_to_video(item)
                    videos.append(video)
                except Exception as e:
                    logger.warning(f"⚠️  Failed to transform trending video: {e}")
                    continue
            
            logger.info(f"✅ Scraped {len(videos)} trending videos for {region}")
            return videos
            
        except ApifyApiError as e:
            logger.error(f"❌ Failed to scrape trending: {e}")
            raise MathValidationError(f"Trending scrape failed: {str(e)}")
    
    def scrape_creator_videos(self, username: str, max_results: int = 50) -> List[TikTokVideo]:
        """
        Scrape videos from a specific TikTok creator/username.
        """
        username = username.strip().lstrip('@')
        
        logger.info(f"👤 Scraping videos for creator: @{username}")
        
        run_input = {
            "profiles": [username],
            "resultsPerPage": min(max_results, 30),
            "maxRequestRetries": 3,
            "maxResults": max_results,
            "getAuthorStats": True,
            "getMusicInfo": True,
            "getHashtags": True,
            "removeDuplicateContent": True,
            "proxy": {"useApifyProxy": True},
            "timeoutMs": 60000,
            "maxCursorIterations": 5
        }
        
        try:
            self._rate_limit()
            
            run = self.client.actor(self.actor_id).call(run_input=run_input)
            dataset_id = run["defaultDatasetId"]
            
            # Fetch results
            dataset_items = self.client.dataset(dataset_id).list_items(clean=True)
            
            videos = []
            for item in dataset_items.items[:max_results]:
                try:
                    video = self._transform_apify_item_to_video(item)
                    videos.append(video)
                except Exception as e:
                    logger.warning(f"⚠️  Failed to transform creator video: {e}")
                    continue
            
            logger.info(f"✅ Scraped {len(videos)} videos for @{username}")
            return videos
            
        except ApifyApiError as e:
            logger.error(f"❌ Failed to scrape creator: {e}")
            raise MathValidationError(f"Creator scrape failed: {str(e)}")
    
    def _transform_apify_item_to_video(self, item: Dict[str, Any]) -> TikTokVideo:
        """
        Transform raw Apify dataset item to structured TikTokVideo object.
        """
        try:
            # Extract basic video info
            video_id = item.get("id", "")
            if not video_id:
                video_id = item.get("videoId", "")
            
            # Extract engagement metrics with fallbacks
            stats = item.get("stats", {})
            likes = stats.get("diggCount", 0) or item.get("diggCount", 0)
            shares = stats.get("shareCount", 0) or item.get("shareCount", 0)
            comments = stats.get("commentCount", 0) or item.get("commentCount", 0)
            views = stats.get("playCount", 0) or item.get("playCount", 0)
            
            # Extract author info
            author = item.get("author", {})
            author_username = author.get("uniqueId", "") or item.get("authorId", "")
            author_stats = author.get("stats", {})
            author_followers = author_stats.get("followerCount", 0) or item.get("authorFollowerCount", 0)
            
            # Extract music/sound info
            music = item.get("music", {})
            sound_id = music.get("id", "")
            sound_title = music.get("title", "")
            
            # Extract hashtags
            hashtags = []
            text = item.get("text", "") or item.get("desc", "")
            if "#" in text:
                import re
                hashtags = re.findall(r'#\w+', text)
                hashtags = [tag.lstrip('#') for tag in hashtags]
            
            # Extract mentions
            mentions = []
            if "@" in text:
                import re
                mentions = re.findall(r'@\w+', text)
                mentions = [mention.lstrip('@') for mention in mentions]
            
            # Create video object
            video = TikTokVideo(
                id=video_id,
                url=f"https://www.tiktok.com/@{author_username}/video/{video_id}",
                caption=text,
                create_time=item.get("createTime", 0) or item.get("timestamp", 0),
                author_username=author_username,
                author_followers=author_followers,
                video_duration=item.get("video", {}).get("duration", 0),
                video_quality=item.get("video", {}).get("ratio", ""),
                likes=likes,
                shares=shares,
                comments=comments,
                views=views,
                hashtags=hashtags,
                mentions=mentions,
                sound_id=sound_id,
                sound_title=sound_title,
                location=item.get("locationCreated", None),
                effect_ids=item.get("effectIds", []),
                stickers=item.get("stickersOnItem", [])
            )
            
            return video
            
        except Exception as e:
            logger.error(f"❌ Failed to transform video item: {e}")
            logger.debug(f"Problematic item: {item}")
            raise MathValidationError(f"Video transformation failed: {str(e)}")
    
    def get_job_status(self, job_id: str) -> ScrapingJob:
        """Get the status of a scraping job."""
        try:
            self._rate_limit()
            
            run = self.client.run(job_id).get()
            
            job = ScrapingJob(
                job_id=job_id,
                status=run["status"],
                created_at=datetime.fromisoformat(run["startedAt"].replace("Z", "+00:00")),
                dataset_id=run.get("defaultDatasetId"),
                items_scraped=run.get("usage", {}).get("ACTOR_COMPUTE_UNITS", 0)
            )
            
            if run.get("finishedAt"):
                job.completed_at = datetime.fromisoformat(run["finishedAt"].replace("Z", "+00:00"))
            
            if run["status"] == "FAILED":
                job.error_message = run.get("errorMessage", "Unknown error")
            
            return job
            
        except ApifyApiError as e:
            logger.error(f"❌ Failed to get job status: {e}")
            raise MathValidationError(f"Status check failed: {str(e)}")
    
    def batch_scrape_hashtags(self, hashtags: List[str], max_results_per_hashtag: int = 50) -> Dict[str, List[TikTokVideo]]:
        """Scrape multiple hashtags in parallel using thread pool."""
        logger.info(f"🔄 Starting batch scrape for {len(hashtags)} hashtags")
        
        results = {}
        
        with ThreadPoolExecutor(max_workers=self.max_concurrent_jobs) as executor:
            future_to_hashtag = {
                executor.submit(self.scrape_hashtag, hashtag, max_results_per_hashtag): hashtag
                for hashtag in hashtags
            }
            
            for future in as_completed(future_to_hashtag):
                hashtag = future_to_hashtag[future]
                try:
                    videos = future.result()
                    results[hashtag] = videos
                    logger.info(f"✅ Completed scraping #{hashtag}: {len(videos)} videos")
                except Exception as e:
                    logger.error(f"❌ Failed to scrape #{hashtag}: {e}")
                    results[hashtag] = []
        
        logger.info(f"✅ Batch scrape completed for {len(results)} hashtags")
        return results


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def test_apify_connection() -> bool:
    """Test that Apify connection and authentication are working"""
    try:
        manager = ApifyManager()
        client = manager.client
        
        # Test authentication by fetching user info
        user_info = client.user().get()
        logger.info(f"✅ Apify authentication successful: {user_info['username']}")
        
        # Test actor exists
        actor_info = client.actor(settings.APIFY_TIKTOK_SCRAPER_ACTOR).get()
        logger.info(f"✅ Actor found: {actor_info['name']} ({actor_info['versionsCount']} versions)")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Apify connection test failed: {e}")
        return False


if __name__ != "__main__":
    try:
        if test_apify_connection():
            print("🔌 ApifyManager ready for TikTok scraping operations")
        else:
            print("⚠️  ApifyManager initialized but connection test failed")
    except Exception as e:
        print(f"⚠️  Apify connection test error: {e}")