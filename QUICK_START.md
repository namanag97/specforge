# Quick Start Guide - 3 Ways to Use

## 🎯 Choose Your Interface

### Option 1: **Web UI** (Recommended - Best UX) ✅

Beautiful web interface with real-time progress, no CLI needed!

```bash
# 1. Install
make install

# 2. Set API key
export GLM_API_KEY=your-api-key-here

# 3. Start Web UI
make web
```

**Opens at:** `http://localhost:8501`

**Features:**
- ✨ Clean, modern UI
- 📊 Real-time progress tracking
- 💾 One-click downloads (MD, PDF, JSON)
- 📈 Visual statistics
- 🔄 Resume sessions
- ⚙️ Settings panel

---

### Option 2: **Use with Claude Code** (Conversational)

Let Claude Code be your interface! Just chat naturally:

**In Claude Code, ask:**
```
"Generate a spec for a marketplace for local farmers"
```

Claude will:
1. Run the agent in the background
2. Show you progress updates
3. Ask clarifying questions
4. Present the final spec
5. Offer exports

**Setup:**
```bash
# 1. Make agent available to Claude
make install

# 2. Set API key in .env
cp .env.example .env
# Edit .env with your key

# 3. That's it! Just ask Claude to generate specs
```

---

### Option 3: **CLI** (For automation/scripts)

```bash
make run IDEA="Your idea here"
```

---

## 🚀 Recommended: Web UI

The **Web UI** is the best experience. Here's what it looks like:

### Homepage
```
┌─────────────────────────────────────────┐
│     📋 Generate Specification           │
├─────────────────────────────────────────┤
│                                         │
│  Enter Your Idea:                       │
│  ┌─────────────────────────────────┐   │
│  │ A marketplace for local farmers │   │
│  │ to sell directly to consumers   │   │
│  └─────────────────────────────────┘   │
│                                         │
│  [🚀 Generate Specification]            │
│                                         │
└─────────────────────────────────────────┘
```

### During Generation
```
┌─────────────────────────────────────────┐
│  🔄 Generating specification...         │
│  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░ 60%             │
│                                         │
│  ✅ Business Layer complete             │
│  ✅ Product Layer complete              │
│  ⏳ Technical Layer in progress...      │
│  ⏹️  Implementation Layer pending       │
│                                         │
└─────────────────────────────────────────┘
```

### Results
```
┌─────────────────────────────────────────┐
│  ✅ Specification Generated!            │
├─────────────────────────────────────────┤
│                                         │
│  📊 Summary:                            │
│  • Confidence: 0.85                     │
│  • Layers: 4/4                          │
│  • Probes Passed: 9/10                  │
│                                         │
│  📦 Downloads:                          │
│  [⬇️ Markdown] [⬇️ PDF] [⬇️ JSON]        │
│                                         │
└─────────────────────────────────────────┘
```

---

## 🎨 Web UI Features

### 1. Generate Tab
- Enter idea (or use examples)
- Real-time progress
- Instant downloads

### 2. Sessions Tab
- View all sessions
- Resume in-progress work
- Export/delete sessions

### 3. Statistics Tab
- API usage & costs
- Success rates
- Performance metrics

### 4. Settings Tab
- Configure API keys
- Tune agent parameters
- Database management

---

## 🎬 Demo Flow

```bash
# Terminal 1: Start Web UI
make web

# Browser automatically opens to http://localhost:8501
```

**Then in the UI:**
1. **Sidebar:** Check API key status (✅ green)
2. **Main:** Enter your idea
3. **Click:** "Generate Specification"
4. **Watch:** Real-time progress through 4 layers
5. **Download:** Get your spec in multiple formats
6. **View:** Statistics and history

---

## 📱 Mobile Friendly

The Web UI works on mobile too! Access from any device on your network:

```bash
make web
# Then visit from phone: http://your-ip:8501
```

---

## 🔧 Configuration

### .env file
```bash
# Required
GLM_API_KEY=your-api-key-here
GLM_BASE_URL=https://api.z.ai/api/paas/v4/
GLM_MODEL=glm-4.7

# Optional
ENVIRONMENT=development
DEBUG=false
AUDIT_ENABLED=true
CACHE_ENABLED=true
```

### Or use Web UI Settings
Go to **Settings tab** → Configure everything visually

---

## 🐛 Troubleshooting

### Web UI won't start
```bash
# Reinstall
make clean
make install
make web
```

### Port 8501 already in use
```bash
# Use different port
streamlit run src/web_ui.py --server.port 8502
```

### API key not working
1. Go to **Settings tab**
2. Enter API key
3. Click "Save"
4. Refresh page

---

## 💡 Pro Tips

### 1. Use Examples
The Web UI has pre-built examples. Click dropdown → Select → Edit → Generate

### 2. Resume Sessions
If generation fails:
- Go to **Sessions tab**
- Find in-progress session
- Click "Resume"

### 3. Export Multiple Formats
Select multiple formats before generating:
- ✅ Markdown
- ✅ PDF
- ✅ JSON

### 4. View Statistics
Track your usage:
- **Statistics tab** → See costs, success rates
- **Audit logs** → Full operation history

---

## 🎯 Comparison

| Feature | Web UI | Claude Code | CLI |
|---------|--------|-------------|-----|
| **UX** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐ |
| **Ease** | Easiest | Natural | Technical |
| **Progress** | Real-time visual | Conversational | Text only |
| **Export** | One-click | Asked | Manual |
| **Stats** | Visual charts | On request | Commands |
| **Resume** | Click button | Just ask | Command |

---

## 🚀 Get Started Now

```bash
# One command to rule them all:
make install && make web
```

Then visit: **http://localhost:8501**

---

## 📞 Need Help?

- **Web UI not loading?** Check browser console (F12)
- **API errors?** Verify key in Settings tab
- **Generation stuck?** Check Statistics → Recent sessions
- **Want CLI instead?** See README.md

---

**Recommended:** Start with **Web UI** for the best experience! 🎨
