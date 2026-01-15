#!/usr/bin/env python3
"""
TrendScout AI - MVP Test Suite
CTO & Lead Architect: Comprehensive testing of all core modules

This script tests the complete MVP implementation to ensure all components work correctly.
Run this after setting up your environment to verify the installation.
"""

import sys
import os
import logging
from typing import List, Dict, Any
from datetime import datetime

# Add current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Test results tracking
test_results: Dict[str, bool] = {}
test_messages: Dict[str, str] = {}


def run_test(test_name: str):
    """Decorator to run tests and track results"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                logger.info(f"🧪 Running test: {test_name}")
                result = func(*args, **kwargs)
                if result is not False:
                    test_results[test_name] = True
                    logger.info(f"✅ Test passed: {test_name}")
                else:
                    test_results[test_name] = False
                    logger.error(f"❌ Test failed: {test_name}")
                return result
            except Exception as e:
                test_results[test_name] = False
                test_messages[test_name] = str(e)
                logger.error(f"❌ Test failed: {test_name} - {e}")
                return False
        return wrapper
    return decorator


@run_test("Configuration Loading")
def test_config():
    """Test configuration module loading"""
    from config import settings
    
    # Test UTS weights
    assert settings.UTS_WEIGHT_SIMILARITY == 0.4
    assert settings.UTS_WEIGHT_UPLIFT == 0.4
    assert settings.UTS_WEIGHT_REACH == 0.2
    
    # Test vector dimensions
    assert settings.CLIP_EMBEDDING_DIM == 512
    
    # Test mathematical validation
    settings.validate_utsc_weights()
    
    return True


@run_test("Mathematical Engine")
def test_math_engine():
    """Test Aristotle Verified mathematical formulas"""
    from math_engine import AristotleMathEngine, validate_mathematical_correctness
    
    # Run built-in validation
    validate_mathematical_correctness()
    
    # Test individual functions
    # Normalized Reach
    nr = AristotleMathEngine.calculate_normalized_reach(1000, 1000)
    assert abs(nr - 1.0) < 1e-10
    
    # Similarity
    sim = AristotleMathEngine.calculate_similarity([1, 0], [1, 0])
    assert abs(sim - 1.0) < 1e-10
    
    # Uplift
    uplift = AristotleMathEngine.calculate_uplift([1000, 2000], [500, 600])
    expected = 1500.0 - 550.0
    assert abs(uplift - expected) < 1e-10
    
    # UTS
    uts = AristotleMathEngine.calculate_uts(0.8, 1000, 1.5)
    expected_uts = 0.4 * 0.8 + 0.4 * 1000 + 0.2 * 1.5
    assert abs(uts - expected_uts) < 1e-10
    
    return True


@run_test("Data Models")
def test_models():
    """Test SQLAlchemy and Pydantic models"""
    from models import (
        Creator, Video, Sound, Hashtag, Location, Trend,
        UTSRequest, UTSResponse,
        TrendStatus, ContentCategory
    )
    import uuid
    
    # Test model instantiation
    creator = Creator(
        id=uuid.uuid4(),
        username="test_user",
        followers_count=1000,
        is_verified=False
    )
    
    video = Video(
        id=uuid.uuid4(),
        tiktok_id="test_video_123",
        creator_id=creator.id,
        views_count=10000,
        likes_count=500,
        posted_at=datetime.now()
    )
    
    # Test Pydantic models
    uts_request = UTSRequest(
        views=10000,
        followers=1000,
        template_reaches=[1000, 2000, 1500],
        baseline_reaches=[500, 600, 400],
        vec_a=[1.0, 0.5, 0.8],
        vec_b=[0.9, 0.6, 0.7]
    )
    
    assert uts_request.views == 10000
    assert len(uts_request.vec_a) == 3
    
    # Test enums
    assert TrendStatus.EMERGING.value == "emerging"
    assert ContentCategory.DANCE.value == "dance"
    
    return True


@run_test("Apify Manager (Requires API Key)")
def test_apify_manager():
    """Test ApifyManager (requires valid API key)"""
    try:
        from scraper_service import ApifyManager, test_apify_connection
        
        # Test connection (will fail without API key)
        if test_apify_connection():
            manager = ApifyManager()
            
            # Test basic functionality
            assert manager.actor_id == "clockworks/tiktok-scraper"
            assert manager.max_concurrent_jobs == 5
            
            return True
        else:
            logger.warning("⚠️  Apify API key not configured, skipping live tests")
            return None  # Skip test if no API key
            
    except Exception as e:
        if "APIFY_TOKEN" in str(e):
            logger.warning("⚠️  APIFY_TOKEN not set, skipping Apify tests")
            return None
        raise


@run_test("Knowledge Graph (Requires Neo4j)")
def test_knowledge_graph():
    """Test Neo4j knowledge graph (requires running Neo4j)"""
    try:
        from graph_manager import GraphManager, test_knowledge_graph
        
        # Test connection
        if test_knowledge_graph():
            manager = GraphManager()
            
            # Test basic operations
            stats = manager.get_network_statistics()
            assert isinstance(stats, dict)
            
            manager.close()
            return True
        else:
            logger.warning("⚠️  Neo4j not available, skipping graph tests")
            return None
            
    except Exception as e:
        if "Neo4j" in str(e) or "connection" in str(e).lower():
            logger.warning("⚠️  Neo4j not available, skipping graph tests")
            return None
        raise


@run_test("Streamlit Dashboard")
def test_streamlit_import():
    """Test Streamlit dashboard imports"""
    try:
        import streamlit
        from dashboard import TrendScoutDashboard
        
        # Test dashboard initialization
        dashboard = TrendScoutDashboard()
        dashboard.init_session_state()
        
        assert hasattr(dashboard, 'apify_manager')
        assert hasattr(dashboard, 'render_uts_calculator_sidebar')
        
        return True
        
    except ImportError as e:
        if "streamlit" in str(e):
            logger.warning("⚠️  Streamlit not installed, skipping dashboard tests")
            return None
        raise


@run_test("Vector Operations")
def test_vector_operations():
    """Test embedding and vector operations"""
    import numpy as np
    
    # Test vector similarity
    from math_engine import BatchMathProcessor
    
    # Create test vectors
    vectors_a = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
    vectors_b = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
    
    # Convert to torch tensors
    import torch
    tensors_a = torch.tensor(vectors_a, dtype=torch.float32)
    tensors_b = torch.tensor(vectors_b, dtype=torch.float32)
    
    # Calculate batch similarity
    similarities = BatchMathProcessor.batch_cosine_similarity(tensors_a, tensors_b)
    
    # First pair should be identical (similarity = 1.0)
    assert abs(similarities[0].item() - 1.0) < 1e-6
    
    # Second pair should be orthogonal (similarity = 0.0)
    assert abs(similarities[1].item() - 0.0) < 1e-6
    
    return True


@run_test("Integration Test")
def test_integration():
    """Test end-to-end integration"""
    from math_engine import AristotleMathEngine
    from models import UTSRequest
    
    # Create a complete UTS calculation
    metrics = AristotleMathEngine.calculate_comprehensive_trend_score(
        views=15000,
        followers=2500,
        template_videos=[1200, 1800, 2100, 1600],
        baseline_videos=[600, 700, 550, 650],
        vec_a=[1.0, 0.8, 0.6, 0.4, 0.2],
        vec_b=[0.9, 0.7, 0.5, 0.6, 0.3]
    )
    
    # Validate results
    assert metrics.normalized_reach > 0
    assert -1.0 <= metrics.similarity <= 1.0
    assert metrics.uplift > 0  # Template should outperform baseline
    assert metrics.universal_trending_score > 0
    
    print(f"Integration Test Results:")
    print(f"  Normalized Reach: {metrics.normalized_reach:.4f}")
    print(f"  Similarity: {metrics.similarity:.4f}")
    print(f"  Uplift: {metrics.uplift:.2f}")
    print(f"  UTS Score: {metrics.universal_trending_score:.2f}")
    
    return True


def print_test_summary():
    """Print summary of all test results"""
    print("\n" + "="*60)
    print("🚀 TRENDSCOUT AI MVP - TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for result in test_results.values() if result is True)
    failed = sum(1 for result in test_results.values() if result is False)
    skipped = sum(1 for result in test_results.values() if result is None)
    total = len(test_results)
    
    print(f"\n📊 Test Results:")
    print(f"  ✅ Passed: {passed}/{total}")
    print(f"  ❌ Failed: {failed}/{total}")
    print(f"  ⚠️  Skipped: {skipped}/{total}")
    
    print(f"\n📋 Detailed Results:")
    for test_name, result in test_results.items():
        status = "✅ PASS" if result is True else "❌ FAIL" if result is False else "⚠️  SKIP"
        message = test_messages.get(test_name, "")
        print(f"  {status} - {test_name}")
        if message:
            print(f"      Error: {message}")
    
    # Overall status
    if failed == 0:
        print(f"\n🎉 All tests passed! TrendScout AI MVP is ready!")
        print(f"🚀 Run 'streamlit run dashboard.py' to start the dashboard")
    else:
        print(f"\n⚠️  {failed} test(s) failed. Please check the errors above.")
        print(f"💡 Skipped tests usually indicate missing API keys or services")
    
    print("="*60)


def main():
    """Run all tests"""
    print("🚀 Starting TrendScout AI MVP Test Suite")
    print("="*60)
    
    # Run all tests
    test_config()
    test_math_engine()
    test_models()
    test_apify_manager()
    test_knowledge_graph()
    test_streamlit_import()
    test_vector_operations()
    test_integration()
    
    # Print summary
    print_test_summary()


if __name__ == "__main__":
    main()