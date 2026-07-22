"""
Premium UI Styles — Industrial Knowledge Intelligence

Dark-mode, glassmorphism-inspired industrial interface
with electric blue accents, smooth animations, and Inter font.
"""

PREMIUM_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

/* ─── Global Reset ─── */
* {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

body {
    background: #060d1f !important;
}

/* ─── Main Container ─── */
.gradio-container {
    max-width: 1400px !important;
    background: transparent !important;
}

/* ─── Header Styles ─── */
.app-header {
    text-align: center;
    padding: 2rem 1rem 1rem;
    position: relative;
}

.app-header h1 {
    font-size: 2.5rem;
    font-weight: 800;
    background: linear-gradient(135deg, #3b82f6, #06b6d4, #10b981);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin: 0;
    letter-spacing: -0.02em;
    text-shadow: none;
}

.app-header p {
    color: #64748b;
    font-size: 1rem;
    margin: 0.3rem 0 0;
    font-weight: 400;
    letter-spacing: 0.04em;
}

/* ─── Glassmorphism Cards ─── */
.glass-card {
    background: rgba(15, 23, 42, 0.7) !important;
    backdrop-filter: blur(20px) !important;
    -webkit-backdrop-filter: blur(20px) !important;
    border: 1px solid rgba(59, 130, 246, 0.15) !important;
    border-radius: 16px !important;
    padding: 1.25rem !important;
    transition: all 0.3s ease !important;
    box-shadow: 0 4px 24px rgba(0, 0, 0, 0.3) !important;
}

.glass-card:hover {
    border-color: rgba(59, 130, 246, 0.35) !important;
    box-shadow: 0 8px 32px rgba(59, 130, 246, 0.1) !important;
}

/* ─── Tab Navigation ─── */
.tab-nav {
    border-bottom: 1px solid rgba(59, 130, 246, 0.2) !important;
    background: rgba(15, 23, 42, 0.5) !important;
    border-radius: 12px 12px 0 0 !important;
    padding: 0.25rem !important;
    gap: 4px !important;
}

.tab-nav button {
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.85rem !important;
    padding: 0.7rem 1.2rem !important;
    border-radius: 8px !important;
    transition: all 0.25s ease !important;
    color: #94a3b8 !important;
    border: none !important;
    background: transparent !important;
}

.tab-nav button:hover {
    color: #e2e8f0 !important;
    background: rgba(59, 130, 246, 0.1) !important;
}

.tab-nav button.selected {
    color: #ffffff !important;
    background: linear-gradient(135deg, rgba(59, 130, 246, 0.3), rgba(6, 182, 212, 0.2)) !important;
    border: 1px solid rgba(59, 130, 246, 0.3) !important;
    box-shadow: 0 2px 12px rgba(59, 130, 246, 0.15) !important;
}

/* ─── Metric Cards ─── */
.metric-card {
    background: linear-gradient(145deg, rgba(15, 23, 42, 0.8), rgba(30, 41, 59, 0.6)) !important;
    border: 1px solid rgba(59, 130, 246, 0.12) !important;
    border-radius: 14px !important;
    padding: 1.2rem !important;
    text-align: center;
    transition: all 0.3s ease !important;
}

.metric-card:hover {
    transform: translateY(-2px);
    border-color: rgba(59, 130, 246, 0.3) !important;
    box-shadow: 0 8px 24px rgba(59, 130, 246, 0.08) !important;
}

.metric-value {
    font-size: 2.2rem;
    font-weight: 800;
    background: linear-gradient(135deg, #3b82f6, #06b6d4);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0;
}

.metric-label {
    color: #94a3b8;
    font-size: 0.8rem;
    font-weight: 500;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    margin-top: 0.3rem;
}

/* ─── Status Badges ─── */
.badge-success {
    display: inline-block;
    padding: 0.25rem 0.75rem;
    border-radius: 9999px;
    background: rgba(16, 185, 129, 0.15);
    color: #34d399;
    font-size: 0.75rem;
    font-weight: 600;
    border: 1px solid rgba(16, 185, 129, 0.25);
}

.badge-warning {
    display: inline-block;
    padding: 0.25rem 0.75rem;
    border-radius: 9999px;
    background: rgba(245, 158, 11, 0.15);
    color: #fbbf24;
    font-size: 0.75rem;
    font-weight: 600;
    border: 1px solid rgba(245, 158, 11, 0.25);
}

.badge-danger {
    display: inline-block;
    padding: 0.25rem 0.75rem;
    border-radius: 9999px;
    background: rgba(239, 68, 68, 0.15);
    color: #f87171;
    font-size: 0.75rem;
    font-weight: 600;
    border: 1px solid rgba(239, 68, 68, 0.25);
}

/* ─── Buttons ─── */
.primary-btn {
    background: linear-gradient(135deg, #3b82f6, #2563eb) !important;
    border: none !important;
    border-radius: 10px !important;
    color: white !important;
    font-weight: 600 !important;
    padding: 0.7rem 1.5rem !important;
    transition: all 0.3s ease !important;
    box-shadow: 0 4px 14px rgba(59, 130, 246, 0.3) !important;
}

.primary-btn:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 6px 20px rgba(59, 130, 246, 0.4) !important;
}

.secondary-btn {
    background: rgba(30, 41, 59, 0.8) !important;
    border: 1px solid rgba(59, 130, 246, 0.2) !important;
    border-radius: 10px !important;
    color: #94a3b8 !important;
    font-weight: 500 !important;
    transition: all 0.3s ease !important;
}

.secondary-btn:hover {
    border-color: rgba(59, 130, 246, 0.4) !important;
    color: #e2e8f0 !important;
}

/* ─── Input Fields ─── */
.gradio-container input[type="text"],
.gradio-container textarea {
    background: rgba(15, 23, 42, 0.6) !important;
    border: 1px solid rgba(59, 130, 246, 0.2) !important;
    border-radius: 10px !important;
    color: #e2e8f0 !important;
    font-family: 'Inter', sans-serif !important;
    transition: all 0.3s ease !important;
}

.gradio-container input[type="text"]:focus,
.gradio-container textarea:focus {
    border-color: rgba(59, 130, 246, 0.5) !important;
    box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1) !important;
}

/* ─── Chat Interface ─── */
.chatbot {
    background: rgba(15, 23, 42, 0.5) !important;
    border-radius: 14px !important;
    border: 1px solid rgba(59, 130, 246, 0.1) !important;
}

/* Gradio 4.x/5.x chatbot message bubbles */
.message.user,
.user.message,
[data-testid="user"] {
    background: linear-gradient(135deg, rgba(59, 130, 246, 0.15), rgba(59, 130, 246, 0.08)) !important;
    border-left: 3px solid #3b82f6 !important;
    border-radius: 12px !important;
    color: #e2e8f0 !important;
}

.message.bot,
.bot.message,
[data-testid="bot"] {
    background: rgba(15, 23, 42, 0.6) !important;
    border-left: 3px solid #10b981 !important;
    border-radius: 12px !important;
    color: #e2e8f0 !important;
}

/* Ensure ALL chatbot text is readable against dark backgrounds */
.chatbot .message-wrap,
.chatbot .messages,
.chatbot .message,
.chatbot .message p,
.chatbot .message span,
.chatbot .message li,
.chatbot .message td,
.chatbot .message th,
.chatbot .message-bubble-border,
.chatbot .bot,
.chatbot .user,
.chatbot [class*="message"],
.chatbot [class*="bubble"] {
    color: #e2e8f0 !important;
}

.chatbot .bot p,
.chatbot .bot span,
.chatbot .bot li,
.chatbot .user p,
.chatbot .user span,
.chatbot .user li,
.chatbot [data-testid="bot"] p,
.chatbot [data-testid="bot"] span,
.chatbot [data-testid="user"] p,
.chatbot [data-testid="user"] span {
    color: #e2e8f0 !important;
}

/* Chat message markdown content */
.chatbot h1, .chatbot h2, .chatbot h3, .chatbot h4 {
    color: #f1f5f9 !important;
}

.chatbot strong, .chatbot b {
    color: #f1f5f9 !important;
}

.chatbot code {
    background: rgba(59, 130, 246, 0.15) !important;
    color: #93c5fd !important;
    padding: 0.15rem 0.4rem !important;
    border-radius: 4px !important;
    font-family: 'JetBrains Mono', monospace !important;
}

.chatbot a {
    color: #60a5fa !important;
}

.chatbot hr {
    border-color: rgba(59, 130, 246, 0.2) !important;
}

/* ─── Markdown Content ─── */
.prose {
    color: #cbd5e1 !important;
}

.prose h1, .prose h2, .prose h3 {
    color: #e2e8f0 !important;
}

.prose strong {
    color: #f1f5f9 !important;
}

.prose code {
    background: rgba(59, 130, 246, 0.1) !important;
    color: #93c5fd !important;
    padding: 0.15rem 0.4rem !important;
    border-radius: 4px !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.85em !important;
}

.prose a {
    color: #60a5fa !important;
    text-decoration: underline;
    text-underline-offset: 2px;
}

.prose hr {
    border-color: rgba(59, 130, 246, 0.2) !important;
    margin: 1rem 0 !important;
}

.prose li {
    color: #cbd5e1 !important;
}

/* ─── Markdown Tables (rendered from | ... | syntax) ─── */
.prose table {
    width: 100% !important;
    border-collapse: collapse !important;
    border-radius: 8px !important;
    overflow: hidden !important;
    margin: 0.75rem 0 !important;
}

.prose th {
    background: rgba(30, 41, 59, 0.8) !important;
    color: #93c5fd !important;
    font-weight: 600 !important;
    text-transform: uppercase !important;
    font-size: 0.75rem !important;
    letter-spacing: 0.05em !important;
    padding: 0.6rem 0.75rem !important;
    border-bottom: 1px solid rgba(59, 130, 246, 0.2) !important;
    text-align: left !important;
}

.prose td {
    background: rgba(15, 23, 42, 0.5) !important;
    color: #cbd5e1 !important;
    padding: 0.5rem 0.75rem !important;
    border-bottom: 1px solid rgba(59, 130, 246, 0.08) !important;
}

.prose tr:hover td {
    background: rgba(59, 130, 246, 0.06) !important;
}

/* ─── File Upload ─── */
.upload-area {
    border: 2px dashed rgba(59, 130, 246, 0.3) !important;
    border-radius: 14px !important;
    background: rgba(15, 23, 42, 0.3) !important;
    transition: all 0.3s ease !important;
}

.upload-area:hover {
    border-color: rgba(59, 130, 246, 0.6) !important;
    background: rgba(59, 130, 246, 0.05) !important;
}

/* ─── DataFrame/Table ─── */
.dataframe {
    border-radius: 12px !important;
    overflow: hidden !important;
}

.dataframe th {
    background: rgba(30, 41, 59, 0.8) !important;
    color: #93c5fd !important;
    font-weight: 600 !important;
    text-transform: uppercase !important;
    font-size: 0.75rem !important;
    letter-spacing: 0.05em !important;
}

.dataframe td {
    background: rgba(15, 23, 42, 0.5) !important;
    color: #cbd5e1 !important;
    border-bottom: 1px solid rgba(59, 130, 246, 0.08) !important;
}

/* ─── Accordion ─── */
.accordion {
    border: 1px solid rgba(59, 130, 246, 0.15) !important;
    border-radius: 12px !important;
    background: rgba(15, 23, 42, 0.4) !important;
}

/* ─── Progress / Loading ─── */
.progress-bar {
    background: linear-gradient(90deg, #3b82f6, #06b6d4, #10b981) !important;
    border-radius: 8px !important;
}

/* ─── Scrollbar ─── */
::-webkit-scrollbar {
    width: 6px;
    height: 6px;
}

::-webkit-scrollbar-track {
    background: rgba(15, 23, 42, 0.3);
}

::-webkit-scrollbar-thumb {
    background: rgba(59, 130, 246, 0.3);
    border-radius: 3px;
}

::-webkit-scrollbar-thumb:hover {
    background: rgba(59, 130, 246, 0.5);
}

/* ─── Animations ─── */
@keyframes fadeInUp {
    from {
        opacity: 0;
        transform: translateY(10px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

.animate-in {
    animation: fadeInUp 0.4s ease-out;
}

@keyframes pulse-glow {
    0%, 100% { box-shadow: 0 0 5px rgba(59, 130, 246, 0.2); }
    50% { box-shadow: 0 0 15px rgba(59, 130, 246, 0.4); }
}

.pulse-glow {
    animation: pulse-glow 2s ease-in-out infinite;
}

/* ─── Footer ─── */
footer {
    display: none !important;
}

/* ─── Responsive ─── */
@media (max-width: 768px) {
    .app-header h1 {
        font-size: 1.8rem;
    }
    
    .metric-value {
        font-size: 1.6rem;
    }
}
"""

# Gradio theme configuration
def get_theme():
    """Get custom Gradio theme."""
    import gradio as gr
    
    return gr.themes.Soft(
        primary_hue=gr.themes.colors.blue,
        secondary_hue=gr.themes.colors.cyan,
        neutral_hue=gr.themes.colors.slate,
        font=gr.themes.GoogleFont("Inter"),
        font_mono=gr.themes.GoogleFont("JetBrains Mono"),
    ).set(
        body_background_fill="#060d1f",
        body_background_fill_dark="#060d1f",
        body_text_color="#e2e8f0",
        body_text_color_dark="#e2e8f0",
        body_text_color_subdued="#94a3b8",
        body_text_color_subdued_dark="#94a3b8",
        block_background_fill="rgba(15, 23, 42, 0.7)",
        block_background_fill_dark="rgba(15, 23, 42, 0.7)",
        block_border_color="rgba(59, 130, 246, 0.15)",
        block_border_color_dark="rgba(59, 130, 246, 0.15)",
        block_label_text_color="#94a3b8",
        block_label_text_color_dark="#94a3b8",
        block_title_text_color="#e2e8f0",
        block_title_text_color_dark="#e2e8f0",
        input_background_fill="rgba(15, 23, 42, 0.6)",
        input_background_fill_dark="rgba(15, 23, 42, 0.6)",
        input_border_color="rgba(59, 130, 246, 0.2)",
        input_border_color_dark="rgba(59, 130, 246, 0.2)",
        button_primary_background_fill="linear-gradient(135deg, #3b82f6, #2563eb)",
        button_primary_background_fill_dark="linear-gradient(135deg, #3b82f6, #2563eb)",
        button_primary_text_color="white",
        button_primary_text_color_dark="white",
        border_color_primary="rgba(59, 130, 246, 0.3)",
        border_color_primary_dark="rgba(59, 130, 246, 0.3)",
    )
