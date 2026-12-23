# 🤖 AI Floor Plan Generation Integration Guide

## Overview
This guide explains how to integrate AI image generation to automatically create floor plan visualizations for your real estate projects.

---

## Option 1: OpenAI DALL-E (🌟 Recommended)

### Why DALL-E?
- ✅ Highest quality floor plan generation
- ✅ Easy to use API
- ✅ Excellent prompt understanding
- ✅ 1024x1024 HD images
- ✅ Good pricing

### Step 1: Get API Key
1. Visit https://platform.openai.com/account/api-keys
2. Create a new API key
3. Copy the key (starts with `sk-`)

### Step 2: Install OpenAI Client
```bash
pip install openai>=1.0.0
```

### Step 3: Configure Secrets
Create `.streamlit/secrets.toml`:
```toml
[openai]
api_key = "sk-your-actual-key-here"
model = "dall-e-3"
image_size = "1024x1024"
quality = "hd"
```

### Step 4: Update Your Code
Replace the `generate_ai_floor_plan_image` function:

```python
from openai import OpenAI
import streamlit as st

@st.cache_data
def generate_ai_floor_plan_image(prompt: str, api_key: Optional[str] = None) -> Optional[str]:
    """Generate floor plan image using OpenAI DALL-E"""
    try:
        if not api_key:
            api_key = st.secrets.get("openai", {}).get("api_key")
        
        if not api_key:
            return None
            
        client = OpenAI(api_key=api_key)
        
        # Enhanced prompt for better results
        enhanced_prompt = f"""
        Professional architectural floor plan visualization:
        {prompt}
        
        Style: Technical drawing, minimalist design, top-down view, 
        accurate measurements shown, professional rendering, 
        luxury apartment design, modern aesthetic
        """
        
        response = client.images.generate(
            model="dall-e-3",
            prompt=enhanced_prompt,
            size="1024x1024",
            quality="hd",
            n=1
        )
        
        return response.data[0].url
    
    except Exception as e:
        st.error(f"Error generating image: {str(e)}")
        return None
```

### Step 5: Use in Your App
```python
# In render_floor_plans function
if st.button(f"🎨 Generate AI Image", key=f"ai_gen_{key}_{project_data.get('id')}"):
    with st.spinner(f"Generating {plan['name']} floor plan with AI..."):
        image_url = generate_ai_floor_plan_image(plan['prompt'])
        if image_url:
            st.image(image_url, caption=f"AI Generated {plan['name']} Floor Plan")
        else:
            st.error("Could not generate image. Check your API key.")
```

### Cost Estimation
- DALL-E 3: $0.08 per image (1024x1024)
- 1 project with 4 floor plans = $0.32
- 100 projects = $32

---

## Option 2: Stability AI (💰 Most Cost-Effective)

### Why Stability AI?
- ✅ Faster generation (1-2 seconds)
- ✅ Cheaper than DALL-E
- ✅ Good quality
- ✅ Lower rate limits

### Setup:
```bash
pip install stability-sdk
```

```python
from stability_sdk.client import StabilityInference
from stability_sdk.interfaces.goai_pb2 import GenerationRequest

@st.cache_data
def generate_ai_floor_plan_image_stability(prompt: str, api_key: Optional[str] = None) -> Optional[str]:
    """Generate using Stability AI"""
    try:
        if not api_key:
            api_key = st.secrets.get("stability_ai", {}).get("api_key")
        
        client = StabilityInference(
            api_key=api_key,
            engine_id="stable-diffusion-v1-6",
            verbose=True
        )
        
        # Note: Stability AI returns binary data, you need to handle storage
        # This is more complex than DALL-E
        
        return "stability-generated-image-url"
    
    except Exception as e:
        st.error(f"Error: {str(e)}")
        return None
```

### Cost Estimation
- Stability AI: $0.009 per image
- 100 projects = $3.60

---

## Option 3: Replicate AI (🚀 Fastest)

### Setup:
```bash
pip install replicate
```

```python
import replicate

@st.cache_data
def generate_ai_floor_plan_replicate(prompt: str, api_key: Optional[str] = None) -> Optional[str]:
    """Generate using Replicate"""
    try:
        output = replicate.run(
            "stability-ai/stable-diffusion:db21e45d3f7023abc9a46839595201d9ba104ac41725a24a221cff122f8e5ac6",
            input={
                "prompt": prompt,
                "num_outputs": 1,
                "height": 1024,
                "width": 1024,
                "guidance_scale": 7.5,
                "num_inference_steps": 50
            }
        )
        return output[0] if output else None
    
    except Exception as e:
        st.error(f"Error: {str(e)}")
        return None
```

---

## Sample Prompts for Different Layouts

### 1 BHK Luxury Apartment:
```
"Premium architectural 1BHK floor plan with 500-650 sqft area. 
Single master bedroom with attached ensuite bathroom, 
open-concept modern kitchen, spacious living room with balcony, 
minimalist design, top-down technical drawing view, 
measurements shown, light color scheme, professional rendering"
```

### 2 BHK Luxury Apartment:
```
"Premium 2BHK floor plan 900-1100 sqft. Master bedroom with ensuite, 
guest bedroom, luxury modular kitchen, separate dining, spacious living area, 
powder room, 2 balconies, contemporary design, architectural drawing, 
premium finishes, light and airy design"
```

### 3 BHK Luxury Apartment:
```
"Luxurious 3BHK floor plan 1400-1600 sqft. Master suite with walk-in closet 
and spa bathroom, 2 guest bedrooms, home office/study, luxury kitchen with 
island counter, formal dining, expansive living room, 2 balconies/terraces, 
premium materials, minimalist aesthetic"
```

### 4 BHK Penthouse:
```
"Ultra-luxury 4BHK penthouse 2000-2400 sqft. 4 spacious bedrooms including 
master suite, 3 luxury bathrooms, home gym, library/study, chef's kitchen, 
multiple living areas, sprawling terraces, floor-to-ceiling windows, 
high-end architectural visualization"
```

---

## Implementation in render_floor_plans Function

```python
def render_floor_plans(project_data: Dict) -> None:
    """Render floor plans for a project with premium styling"""
    floor_plans = get_ai_floor_plans(project_data.get("name", "Project"), 1)
    
    st.markdown("### 🏗️ Available Floor Plans")
    
    # Create grid of floor plans
    cols = st.columns(len(floor_plans))
    
    for idx, (key, plan) in enumerate(floor_plans.items()):
        with cols[idx]:
            st.markdown(f"""
            <div class="floor-plan-card">
                <div class="floor-plan-title">{plan['name']}</div>
                <img src="{plan['image_url']}" width="100%" style="border-radius: 8px; margin: 10px 0;">
                <div class="floor-plan-details">
                    <strong>Area:</strong> {plan['sqft']} sqft<br>
                    <strong>Layout:</strong> {plan['rooms']}
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            # Generate AI image
            if st.button(f"🎨 AI Generate", key=f"ai_gen_{key}_{project_data.get('id')}"):
                with st.spinner(f"🤖 Creating {plan['name']} visualization..."):
                    image_url = generate_ai_floor_plan_image(plan['prompt'])
                    if image_url:
                        st.success("✅ Image generated successfully!")
                        st.image(image_url, caption=f"AI-Generated {plan['name']} Floor Plan")
                    else:
                        st.warning("⚠️ Could not generate image. Check API key and limits.")
```

---

## Best Practices

### 1. Prompt Engineering
- ✅ Be specific about style (modern, luxury, minimalist)
- ✅ Include dimensions and room count
- ✅ Mention premium finishes
- ✅ Specify view angle (top-down, 3D, etc.)

### 2. Error Handling
```python
try:
    # API call here
except Exception as e:
    st.error(f"Generation failed: {str(e)}")
    st.info("Tip: Check API key, rate limits, and internet connection")
```

### 3. Caching
```python
@st.cache_data(ttl=86400)  # Cache for 24 hours
def generate_ai_floor_plan_image(prompt: str, api_key: Optional[str] = None):
    # Prevents regenerating same image multiple times
    # Saves API costs
```

### 4. Rate Limiting
```python
import time

def generate_with_rate_limit(prompt: str):
    time.sleep(1)  # 1 second between requests
    return generate_ai_floor_plan_image(prompt)
```

---

## Troubleshooting

### "API key not found"
- Check `.streamlit/secrets.toml` exists
- Verify key is correct
- Ensure no extra spaces or quotes

### "Rate limit exceeded"
- Add delay between requests
- Use caching to avoid regenerating same images
- Upgrade API plan

### "Poor quality images"
- Improve prompt wording
- Increase guidance scale (7.5 to 15)
- Increase inference steps (50 to 100)
- Use different model

### "API call failing"
- Check internet connection
- Verify API key is valid
- Check API service status
- Review error message details

---

## Cost Comparison Table

| Service | Price | Quality | Speed | Setup |
|---------|-------|---------|-------|-------|
| DALL-E | $0.08/image | ⭐⭐⭐⭐⭐ | 🟡 Slow | Easy |
| Stability AI | $0.009/image | ⭐⭐⭐ | 🟢 Fast | Medium |
| Replicate | $0.015/image | ⭐⭐⭐ | 🟢 Fast | Medium |
| Midjourney | $10-100/month | ⭐⭐⭐⭐⭐ | 🟡 Slow | Hard |

---

## Example: Full Integration

```python
import streamlit as st
from openai import OpenAI

@st.cache_data
def initialize_ai_client():
    """Initialize OpenAI client"""
    api_key = st.secrets.get("openai", {}).get("api_key")
    if api_key:
        return OpenAI(api_key=api_key)
    return None

@st.cache_data
def generate_floor_plan(project_name: str, bhk_type: str, sqft_range: str, api_key: Optional[str] = None) -> Optional[str]:
    """Generate a floor plan"""
    client = initialize_ai_client()
    if not client:
        return None
    
    prompt = f"""
    Professional luxury apartment floor plan for {project_name}:
    - Type: {bhk_type}
    - Area: {sqft_range} sqft
    - Style: Modern minimalist, premium finishes
    - View: Architectural top-down drawing
    - Include: All rooms, dimensions, modern luxury design elements
    """
    
    try:
        response = client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            size="1024x1024",
            quality="hd",
            n=1
        )
        return response.data[0].url
    except Exception as e:
        st.error(f"Error: {e}")
        return None

# Usage
if st.button("Generate 3BHK Floor Plan"):
    url = generate_floor_plan("Prestige Towers", "3BHK", "1400-1600", st.secrets.get("openai", {}).get("api_key"))
    if url:
        st.image(url)
```

---

## Next Steps

1. ✅ Choose your AI service provider
2. ✅ Get API credentials
3. ✅ Configure secrets.toml
4. ✅ Implement the integration
5. ✅ Test with sample projects
6. ✅ Monitor costs and quality
7. ✅ Optimize prompts based on results

---

**Happy generating! 🎨**
