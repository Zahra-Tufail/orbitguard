# ► OrbitGuard — Quick Deploy in 5 Minutes

**Goal:** Get your app live at `https://your-username-orbitguard.streamlit.app` in under 5 minutes.

---

## Step 1: GitHub Setup (2 min)

### A. Push code to GitHub
```bash
cd /path/to/orbitguard
git init
git add .
git commit -m "Add OrbitGuard"
git remote add origin https://github.com/YOUR_USERNAME/orbitguard.git
git branch -M main
git push -u origin main
```

### B. Make repo PUBLIC
1. Go to https://github.com/YOUR_USERNAME/orbitguard/settings
2. Scroll to "Danger Zone" → "Change repository visibility"
3. Select "Public"
4. Click "Change visibility"

---

## Step 2: Streamlit Cloud Deploy (3 min)

### A. Sign in to Streamlit Cloud
1. Go to https://share.streamlit.io
2. Click "Sign in with GitHub"
3. Authorize Streamlit

### B. Create new app
1. Click "New app" (top right)
2. Fill form:
   - **Repository:** `YOUR_USERNAME/orbitguard`
   - **Branch:** `main`
   - **Main file:** `app.py`
3. Click "Deploy!"

### C. Wait & Test
- Deployment takes 3-5 minutes
- When done, you get a URL: `https://your-username-orbitguard.streamlit.app`
- Click it and test!

---

## ✅ You're Done!

Your app is now **live and public** 🎉

### Share your URL:
```
🛰️ https://your-username-orbitguard.streamlit.app
```

### Add to CV:
```
"Built OrbitGuard, a real-time space debris collision risk analyzer 
using live TLE orbital data from CelesTrak, SGP4 propagation, Monte Carlo 
simulation, and scikit-learn Isolation Forest anomaly detection. Deployed 
as an interactive Streamlit web app at https://your-username-orbitguard.streamlit.app"
```

---

## If Something Goes Wrong

1. **App won't deploy?** Check GitHub repo is PUBLIC
2. **Looks like your app is having trouble?** Wait 30s and refresh
3. **Data not showing?** This is normal on first load (45-60s to propagate orbits)
4. **App goes to sleep after 1 hour?** Normal on free tier; refresh to wake it

**Find help:** See [DEPLOYMENT.md](./DEPLOYMENT.md) for detailed troubleshooting.

---

## Next Steps (Optional)

- [ ] Add badge to GitHub README:
  ```markdown
  [![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://your-username-orbitguard.streamlit.app)
  ```
- [ ] Share on LinkedIn
- [ ] Post on Twitter/X
- [ ] Add to portfolio website

---

**Questions?** Read the full guides:
- [README.md](./README.md) — Project overview
- [DEPLOYMENT.md](./DEPLOYMENT.md) — Complete deployment + troubleshooting
- [DEPLOYMENT_CHECKLIST.md](./DEPLOYMENT_CHECKLIST.md) — Full feature summary
