# OrbitGuard Deployment Guide

This guide provides step-by-step instructions to deploy OrbitGuard to **Streamlit Community Cloud** for free, public access.

---

## Pre-Deployment Checklist

- [ ] Verify `app.py` is in the root of the project
- [ ] All dependencies are pinned in `requirements.txt`
- [ ] `.streamlit/config.toml` is present
- [ ] `.gitignore` includes common Python/Streamlit ignores
- [ ] Project is in a public GitHub repository
- [ ] No hardcoded secrets (API keys, passwords) in code

---

## Step 1: Create and Push GitHub Repository

### 1.1 Initialize Git (if not already done)

```bash
cd /path/to/orbitguard
git init
git add .
git commit -m "Initial OrbitGuard commit"
```

### 1.2 Create a Public Repository on GitHub

1. Go to [github.com/new](https://github.com/new)
2. Repository name: `orbitguard`
3. Description: "Real-time space debris collision risk analyzer using live TLE data from CelesTrak, SGP4 propagation, and ML anomaly detection."
4. Set to **Public**
5. Do NOT initialize with README/gitignore (we have them locally)
6. Click "Create repository"

### 1.3 Push to GitHub

```bash
git remote add origin https://github.com/YOUR_USERNAME/orbitguard.git
git branch -M main
git push -u origin main
```

---

## Step 2: Deploy to Streamlit Community Cloud

### 2.1 Sign In or Create an Account

1. Go to [https://share.streamlit.io](https://share.streamlit.io)
2. Click "Sign in with GitHub" or "Sign up with GitHub"
3. Authorize Streamlit to access your GitHub account

### 2.2 Deploy the App

1. Click **"New app"** button (top right)
2. Fill in the form:
   - **GitHub repository:** `YOUR_USERNAME/orbitguard`
   - **Branch:** `main`
   - **Main file path:** `app.py`
3. Click **"Deploy!"**

### 2.3 Wait for Deployment

- Initial deployment takes 3-5 minutes
- You'll see a live log of build and startup
- Once complete, you get a public URL: `https://your-username-orbitguard.streamlit.app`

---

## Step 3: Streamlit Cloud Configuration

The `.streamlit/config.toml` file is already optimized for the **free tier** constraints:

### Memory Limits
- **Free tier:** 1 GB RAM per app instance
- **Duration:** App stays alive for ~2 hours with activity, then sleeps
- **Concurrent:** Only 1 active user session at a time on free tier

### Timeout Handling
- **Default timeout:** 30 seconds for data fetching
- **Max app run time:** 300 seconds (5 minutes) before restart
- **Recommended settings:** Configured in `.streamlit/config.toml`

### Performance Optimizations Already Applied
- **Adaptive time-stepping:** At >300 objects, timestep granularity reduces from 10min to 20min
- **Adaptive Monte Carlo:** At >300 objects, simulations capped at 300 (vs. user slider)
- **TLE caching:** 1-hour TTL to avoid redundant fetches
- **Position caching:** Current positions cached for 10 minutes
- **Lazy anomaly detection:** Only top 20 conjunctions get Monte Carlo probabilities

---

## Step 4: Test the Deployment

1. Open your app URL in a browser
2. Test functionality:
   - [ ] 3D globe renders with colored points
   - [ ] Sidebar controls are responsive
   - [ ] Tab switching works smoothly
   - [ ] Conjunction table displays with data
   - [ ] Charts render in Risk Analysis tab
3. Test on mobile browser (responsiveness)

---

## Step 5: Share and Promote

### Add to Your CV/Portfolio
```
"Built OrbitGuard, a real-time space debris collision risk analyzer using live TLE orbital data 
from CelesTrak (18,000+ tracked objects). Applied SGP4 orbital propagation to compute trajectories, 
Monte Carlo simulation to estimate collision probability under TLE uncertainty, and scikit-learn 
Isolation Forest for anomalous orbit detection. Deployed as an interactive Streamlit web app with 
a live 3D Plotly globe, publicly accessible at https://your-username-orbitguard.streamlit.app"
```

### Add to README Badge
In `README.md`, add:
```markdown
[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://your-username-orbitguard.streamlit.app)
```

### Share URLs
- GitHub: `https://github.com/YOUR_USERNAME/orbitguard`
- Live app: `https://your-username-orbitguard.streamlit.app`
- LinkedIn: Mention in your profile headline/bio

---

## Troubleshooting

### Issue: "App is sleeping" after 1 hour of inactivity

**Solution:** This is normal on free tier. App wakes automatically when you visit the URL. First load after sleep takes 30-60 seconds.

### Issue: "Looks like your app is having trouble"

**Possible causes:**
- Network timeout fetching TLE data from CelesTrak
- Memory exhaustion with too many objects

**Solution:**
1. Reduce `max_objects` slider to 200 or less
2. Check internet connectivity
3. View logs: Click "Settings" → "Logs" in Streamlit Cloud dashboard

### Issue: "Data is unavailable right now" when TLE fetch fails

**Solution:** 
- This is expected if CelesTrak is temporarily down
- Fallback to cached data automatically
- Try refreshing after 1 minute
- CelesTrak is extremely reliable (99.9% uptime)

### Issue: Monte Carlo probabilities take too long to compute

**Solution:**
- They are already auto-capped to 300 simulations for large catalogs
- Reduce `Monte Carlo simulations` slider to 100 on first run
- Performance will improve after 2nd run (caching)

### Issue: 3D globe not rendering

**Solution:**
- May be a Plotly rendering issue in mobile browser
- Try refreshing the page
- Ensure JavaScript is enabled
- Works best in Chrome/Firefox on desktop

---

## Advanced Deployment Options

### Option A: Upgrade to Streamlit Pro ($10/month)
- Larger apps (3 GB RAM)
- More compute
- Custom domain
- Priority support

**Not needed** for OrbitGuard unless you scale beyond 500 objects.

### Option B: Self-Host on Heroku / Railway / PythonAnywhere
- Full control over resources
- Custom domains
- More expensive but more flexible

Falls outside free tier scope.

---

## Maintenance & Updates

### To Update the App

```bash
# Make changes locally
git add .
git commit -m "Describe your changes"
git push origin main
```

Streamlit Cloud automatically redeploys within 1-2 minutes.

### To Clear Cache

In app sidebar, click "Refresh live data" button. This clears all cached data and refetches TLE catalog.

---

## Expected Performance

On **Streamlit Community Cloud free tier** with default settings:

| Metric | Performance |
|--------|-------------|
| App startup | 3-5 seconds |
| TLE fetch | 2-5 seconds (cached for 1 hour) |
| SGP4 propagation (200 objects, 72 timesteps) | 10-15 seconds |
| Conjunction detection | <2 seconds (NumPy broadcasting) |
| Isolation Forest anomaly detection | <1 second |
| Monte Carlo (top 20 pairs, 300 sims) | 15-30 seconds |
| **Total cold start** | ~45-60 seconds |
| **Warm start (cached)** | ~2-3 seconds |

---

## Support & Troubleshooting

- **Streamlit Docs:** https://docs.streamlit.io
- **Streamlit Cloud Docs:** https://docs.streamlit.io/streamlit-community-cloud
- **GitHub Issues:** Post in your `orbitguard` repository Issues section
- **CelesTrak Status:** https://celestrak.org (check if data source is available)

---

## Security Notes

- No sensitive data is stored or transmitted
- TLE data is public domain (NORAD)
- App does NOT use any external APIs requiring authentication
- All computation is local to your Streamlit Cloud instance
- Logs are private (only accessible to you)

---

**Deployment complete!** Your app is now public and ready to share. 🛰️
