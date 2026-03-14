import asyncio
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

conn = psycopg2.connect(os.getenv("DATABASE_URL"))
cur = conn.cursor()

SAMPLE_SCRIPTS = [
    {
        "title": "How I Made $10,000 in 30 Days",
        "hook": "What if I told you that you could make $10,000 in just 30 days without any prior experience? In this video, I'm going to show you exactly how I did it...",
        "content": """What if I told you that you could make $10,000 in just 30 days without any prior experience? In this video, I'm going to show you exactly how I did it using three simple strategies that anyone can implement.

First, I focused on one high-ticket offer that paid me $500 per sale. I didn't try to sell cheap products. Instead, I positioned myself as a premium service provider.

Second, I leveraged automation. I set up email sequences that worked while I slept. My business was making money even when I wasn't actively working.

Third, I tracked everything. Every metric, every conversion, every dollar spent on advertising. I optimized what was working and cut what wasn't.

The results? In 30 days, I made exactly $10,247. Want to know the exact steps? Keep watching.""",
        "category": "Educational",
        "performance_score": 95,
        "views": 2500000,
        "engagement_rate": 0.12,
    },
    {
        "title": "The SECRET to Going Viral (2024 Algorithm)",
        "hook": "Stop guessing what the algorithm wants. After analyzing 1,000 viral videos, I found the ONE pattern that every successful video has in common...",
        "content": """Stop guessing what the algorithm wants. After analyzing 1,000 viral videos, I found the ONE pattern that every successful video has in common.

It's not about posting at the right time. It's not about using trending sounds. And it's definitely not about buying views.

The secret is emotional engagement in the first 3 seconds. Every viral video hooks viewers with a specific emotion: curiosity, shock, or fear.

Let me show you examples. Notice how each video starts with a hook that makes you feel something immediately. They're not giving you all the information upfront. They're creating a gap that your brain desperately wants to close.

That's why you're watching until the end. That's why you're commenting. That's why you're sharing.

In this video, I'm breaking down the exact formula I use to go viral consistently. Make sure you watch until the end because I'll share my complete viral video template.""",
        "category": "Tutorial",
        "performance_score": 92,
        "views": 5000000,
        "engagement_rate": 0.15,
    },
    {
        "title": "I Tried Living Like a Billionaire for 30 Days",
        "hook": "What happens when an ordinary person tries to live like a billionaire for 30 days? I hired the same trainer, ate the same food, and even rented the same penthouse...",
        "content": """What happens when an ordinary person tries to live like a billionaire for 30 days? I hired the same trainer, ate the same food, and even rented the same penthouse.

Day 1: I woke up at 5 AM, had my first meeting with a life coach, and started my day with cold exposure therapy. This is what billionaires actually do in the morning.

Day 7: My energy levels were through the roof. I was making decisions faster, thinking clearer. The environment was actually changing my behavior.

Day 14: I noticed something strange. The way people treated me was different. I was getting better service, better attention. Was this all in my head?

Day 30: Here's what I learned about the billionaire mindset and what I'll actually keep doing.

This experiment changed my perspective completely. Click to watch the full journey.""",
        "category": "Entertainment",
        "performance_score": 88,
        "views": 3200000,
        "engagement_rate": 0.11,
    },
    {
        "title": "Build Your First App in 10 Minutes",
        "hook": "You don't need to be a coder to build a real app. In this video, I'll show you how to build a fully functional app in less than 10 minutes using no-code tools...",
        "content": """You don't need to be a coder to build a real app. In this video, I'll show you how to build a fully functional app in less than 10 minutes using no-code tools.

Step 1: Go to the platform and create your account. It's free to start.

Step 2: Choose from their templates. I'll use the food delivery template for this example.

Step 3: Customize your colors, logo, and branding. Make it yours.

Step 4: Add your products or services. This is where you input your data.

Step 5: Connect your payment processor. Now you can actually take orders.

Step 6: Publish and share your link. It's that simple.

Within 10 minutes, you have a real app that can take orders, process payments, and send notifications. This is the future of entrepreneurship.

If you want the detailed walkthrough, watch the rest of this video.""",
        "category": "How-to",
        "performance_score": 85,
        "views": 1800000,
        "engagement_rate": 0.09,
    },
    {
        "title": "Why You're Still Broke (Hard Truth)",
        "hook": "I'm going to be honest with you. The reason you're not rich yet is simpler than you think. It's not about working harder or finding the right opportunity...",
        "content": """I'm going to be honest with you. The reason you're not rich yet is simpler than you think. It's not about working harder or finding the right opportunity.

It's about your money habits. Specifically, these three habits that are keeping you broke:

Number 1: You're spending to impress people who don't care about you. That car, that phone, those clothes - nobody's noticing as much as you think.

Number 2: You're not investing in yourself. You're buying courses but not implementing. You're consuming but not creating.

Number 3: You're waiting for the perfect moment. There's no perfect time to start. There's only now.

The truth hurts, but it's the only way to change. Start today. Download my free budget template in the description below.

If this video resonated with you, drop a comment below with your biggest takeaway. Let's have an honest conversation.""",
        "category": "Educational",
        "performance_score": 82,
        "views": 980000,
        "engagement_rate": 0.08,
    },
]

async def generate_embedding(text: str):
    import httpx
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:11434/api/embeddings",
            json={"model": "nomic-embed-text", "prompt": text},
            timeout=120.0,
        )
        response.raise_for_status()
        return response.json()["embedding"]

async def seed_data():
    print("Generating embeddings for sample scripts...")
    
    for script in SAMPLE_SCRIPTS:
        combined_text = f"{script['hook']} {script['content'][:500]}"
        embedding = await generate_embedding(combined_text)
        
        cur.execute("""
            INSERT INTO scripts (title, hook, content, category, performance_score, views, engagement_rate, embedding)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            script["title"],
            script["hook"],
            script["content"],
            script["category"],
            script["performance_score"],
            script["views"],
            script["engagement_rate"],
            embedding,
        ))
        print(f"Added: {script['title']}")
    
    conn.commit()
    print("Sample data seeded successfully!")

asyncio.run(seed_data())
cur.close()
conn.close()
