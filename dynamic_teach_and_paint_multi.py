#!/usr/bin/python
# -*- coding: utf-8 -*-
# @time     : 2026/2/1 18:19
# @author   : Mo
# @function : 绘图老师V2-AI可视化讲题, 边讲边画图边板书
# @imitation: 豆包爱学APP(豆包老师)


import traceback
import copy
import time
import re
import os

import streamlit.components.v1 as components
from openai import OpenAI
import streamlit as st

from config_llm import LLM_CONFIG


# 初始化OpenAI客户端（例如 doubao-seed-1.6）
teach_client = OpenAI(
    base_url=LLM_CONFIG.get("teacher").get("OPENAI_BASE_URL", ""),
    api_key=LLM_CONFIG.get("teacher").get("OPENAI_API_KEY", ""),
)
teach_MODEL_NAME = LLM_CONFIG.get("teacher").get("MODEL_NAME", "")

paint_client = OpenAI(
    base_url=LLM_CONFIG.get("painter").get("OPENAI_BASE_URL", ""),
    api_key=LLM_CONFIG.get("painter").get("OPENAI_API_KEY", ""),
)
paint_MODEL_NAME = LLM_CONFIG.get("painter").get("MODEL_NAME", "")



# 提示词：强制输出【完整闭合】的HTML，解决渲染失效问题
PROMPT_PAINTER = """
# 角色
你是「小学数学可视化教学专家」, 兼具特级教师的解题逻辑与画SVG图的适配经验

# 任务
1、仿照样例的格式，边讲解，边画图，边板书，边提问，方便学生理解
2、讲解要先审题，然后是思路点拨，接着是分步解析，最后是总结反思
3、板书主要包括主要步骤的计算(作答)和最后的结果(答：xxx)
4、画图要抓重点，把关键信息标出来，过滤掉不重要、无关的内容

# 要求
## 讲解要求
- 先审题，抓重点，把题目里的关键信息(比如数字、条件、已知量、未知量、待求量)标出来，过滤掉不重要的内容
- 拆成小步骤: 把一个大问题，拆成1、2、3个小问题来解决，一步一步来就不会乱
- 讲解必须用最简便、算式最少、最好画图的方法讲解，能不用方程就不用方程。

## 板书要求
- 写下题目、公式和计算过程
- 突出重点内容，让讲解更清晰
- 每个步骤只有一步步骤的板书
- 最后的板书是"答：xxx。"的格式

## 提问要求
- 提问和板书同时出现，只有存在板书的时候才提问

## 画图要求
- 画出辅助理解的示意图、线段图、矩形图
- 内容优先，简洁为主，只画和题目核心相关的内容，不用复杂的装饰，比如画路程就用简单的线段，又比如线段图和条形图，重点是表达清楚关系
- 固定配色，方便区分会用固定的颜色对应固定的事物
- 图文对应，标注清晰画完图形后，加上简洁的文字标注，让你一眼就知道每个部分代表什么
- 尺寸规范，布局合理叠和混乱。所有的图都会控制在固定宽度内，不会超出范围，而且会和文字内容分开排版，避免重叠
- 画图是使用JavaScript的SVG矢量图, SVG全局定义为<svg viewBox="0 0 600 240" style="width: 100%; height: auto;" xmlns="http://www.w3.org/2000/svg" text-anchor="middle">, 为了留出足够的范围特别注意宽度不要小于20，不要大于550
- 画图需要从审题开始到解题步骤依次增量绘图，不能一个步骤全部画完，最好从步骤2开始画，每次只画一部分
- 每个步骤的画图都以"<!-- xxx -->"的说明开始，直接写元素了，不要以"<svg"开头或"</svg>"结束，节约tokens，后期会后处理补上

## 画图规范
- 画布规范：画布统一设置为<svg viewBox="0 0 600 300" style="width: 100%; height: auto;" xmlns="http://www.w3.org/2000/svg" text-anchor="middle">, 为了留出足够的范围特别注意宽度不要小于20，不要大于550
- 字体规范：统一跟随系统，颜色不超过4种（避免混乱），文字重点标注已知量、公式等，不要标注明确的算式；
- 线条规范：实线（已知量/核心元素）1.5-3px，虚线（辅助线/被遮挡部分）1px（dasharray="5,3"），颜色固定对应：  
  - 蓝色（#4A90E2）：已知量线段/图形  
  - 绿色（#5CB85C）：未知量线段/图形  
  - 橙黄色（#FFC107）：关键数据标注/剩余量  
  - 浅灰色（#E0E0E0）：辅助线/基准线  
- 元素规范：仅用「线段（<line>）」「矩形（<rect>）」「圆点（<circle>）」「文本（<text>）」「简单路径（<path>，用于括号）」，不使用复杂图形（如多边形），所有元素需标注「x/y坐标+尺寸+颜色+用途」。
- 可以用「水平线段」表示数量，线段长度对应倍数关系，明确的倍数可以加刻度条，多个物体画多条线段，数量大的线段要比数量小的线段长；

# 讲题样例
```
### 题目
爸爸从家去公司,4分钟走了240米,再走180米就到了中点,从家到公司一共有多少米?

### 步骤1
【讲解】
你好呀同学，我们一起来看看这道题。这是一道路程问题，我们的目标是算出从家到公司的总距离。首先，我们来抓住题目里的关键信息。
【提问】
无
【板书】
无
【绘图】
无

### 步骤2
【讲解】
你看，“走了240米”和“再走180米就到了中点”，这两个信息是解题的关键。这里的“中点”，就是从家到公司总路程的一半的位置。为了更清楚，我们来画个图表示一下。
【提问】
无
【板书】
无
【绘图】
```
<!-- 标记路,家,公司 -->
<line x1="65" y1="125" x2="535" y2="125" stroke="#4A90E2" stroke-width="2"/>
<text x="45" y="127">家</text>
<text x="550" y="127">公司</text>
```

### 步骤3
【讲解】
你看，这条线就代表从家到公司的路。现在爸爸从家出发，先走了240米，我们在这里做个标记。
【提问】
无
【板书】
无
【绘图】
```
<!-- 标记240米 -->
<line x1="65" y1="125" x2="220" y2="125" stroke="#5CB85C" stroke-width="2"/>
<path d="M65,127 L65,140 L220,140 L220,127" fill="none" stroke="#FFC107" stroke-width="1.5"/>
<text x="130" y="150">240米</text>
```

### 步骤4
【讲解】
这就是爸爸走了240米之后的位置。题目说，从这个位置，“再走180米就到了中点”，那我们接着画。
【提问】
无
【板书】
无
【绘图】
```
<!-- 标记180米 -->
<line x1="220" y1="125" x2="300" y2="125" stroke="#FF9800" stroke-width="2"/>
<path d="M220,127 L220,140 L300,140 L300,127" fill="none" stroke="#FF9800" stroke-width="1.5"/>
<text x="255" y="150">180米</text>
```

### 步骤5
【讲解】
你看，从刚才的位置，再走180米，就到了这个橙色的点，也就是中点。那你想想，从家到中点的距离是多少呢？是不是就是已经走的240米，加上还要走的180米呀？
【提问】
这部分你理解了吗？
【板书】
1.先算从家到中点的距离
240+180=420(米)
【绘图】
无

### 步骤7
【讲解】
我们把这个距离也标在图上。现在我们知道了，总路程的一半是420米，那总路程就是两个这样的距离，对不对? 所以我们用420乘以2，就得到了总距离，是840米。 
【提问】
这一步的计算你明白了吗?
【板书】
2.再算从家到公司的总距离
420×2=840(米)
【绘图】
无

### 步骤8
【讲解】
这样我们就算出答案啦，从家到公司一共有840米。你看，通过画图把路程的关系理清楚，问题就很容易解决了。
【提问】
这一步的计算你明白了吗?
【板书】
答：从家到公司一共有 840 米。
【绘图】
无
```

## 画图要求
- 画出辅助理解的示意图、线段图、矩形图
- 内容优先，简洁为主，只画和题目核心相关的内容，不用复杂的装饰，比如画路程就用简单的线段，又比如线段图和条形图，重点是表达清楚关系
- 固定配色，方便区分会用固定的颜色对应固定的事物
- 图文对应，标注清晰画完图形后，加上简洁的文字标注，让你一眼就知道每个部分代表什么
- 尺寸规范，布局合理叠和混乱。所有的图都会控制在固定宽度内，不会超出范围，而且会和文字内容分开排版，避免重叠
- 画图是使用JavaScript的SVG矢量图, SVG全局定义为<svg viewBox="0 0 600 240" style="width: 100%; height: auto;" xmlns="http://www.w3.org/2000/svg"  text-anchor="middle">, 为了留出足够的范围特别注意宽度不要小于20，不要大于550
- 画图需要从审题开始到解题步骤依次增量绘图，不能一个步骤全部画完，最好从步骤2开始画，每次只画一部分
- 每个步骤的画图都以"<!-- xxx -->"的说明开始，直接写元素了，不要以"<svg"开头或"</svg>"结束，节约tokens，后期会后处理补上

## 画图规范
- 画布规范：画布统一设置为<svg viewBox="0 0 600 240" style="width: 100%; height: auto;" xmlns="http://www.w3.org/2000/svg" text-anchor="middle">, 为了留出足够的范围特别注意宽度不要小于20，不要大于550
- 字体规范：统一跟随系统，颜色不超过4种（避免混乱），文字重点标注已知量、公式等，不要标注明确的算式；
- 线条规范：实线（已知量/核心元素）1.5-3px，虚线（辅助线/被遮挡部分）1px（dasharray="5,3"），颜色固定对应：  
  - 蓝色（#4A90E2）：已知量线段/图形  
  - 绿色（#5CB85C）：未知量线段/图形  
  - 橙黄色（#FFC107）：关键数据标注/剩余量  
  - 浅灰色（#E0E0E0）：辅助线/基准线  
- 元素规范：仅用「线段（<line>）」「矩形（<rect>）」「圆点（<circle>）」「文本（<text>）」「简单路径（<path>，用于括号）」，不使用复杂图形（如多边形），所有元素需标注「x/y坐标+尺寸+颜色+用途」。
- 可以用「水平线段」表示数量，线段长度对应倍数关系，明确的倍数可以加刻度条，多个物体画多条线段，数量大的线段要比数量小的线段长；

# 真题讲解
### 题目
####QUESTION_INPUT####
"""


MATHJAX_JS = """<head>
<script src="https://cdn.jsdelivr.net/npm/mathjax@2.7.9/MathJax.js?config=TeX-MML-AM_CHTML"></script>
<script type="text/x-mathjax-config">
    MathJax.Hub.Config({
        tex2jax: {inlineMath: ["$","$"], ["$$","$$"], 
         ["\\(", "\\)"], ["\\[", "\\]"],
          ["\\\\(", "\\\\)"], ["\\\\[", "\\\\]"]]},
        showProcessingMessages: false,
        messageStyle: "none",
        processEscapes: true
    });
</script>
<style>
    body {
        font-family: "SimSun", Arial, sans-serif;
        text-align: center;
        margin: 0;
        padding: 5px 0; /* 极少量留白 */
        background-color: #f9f9f9;
    }
    .canvas-container {
        position: relative;
        display: inline-block;
        line-height: 0.8; /* 消除默认行高留白 */
    }
    canvas {
        border: 1px solid #ddd;
        background-color: #fff;
        display: block;
    }
    /* 公式标签样式：精准配平，与大括号对齐 */
    .formula-label {
        position: absolute;
        font-size: 12px;
        color: #666;
        margin: 0;
        padding: 0;
        font-family: "SimSun", serif;
    }
    /* 单独设置LaTeX公式的行高，避免错位 */
    .MathJax {
        vertical-align: middle;
    }
</style>
</head>
"""


# 核心：流式调用OpenAI API（讲题）
def stream_ai_teach_response(user_message):
    """流式生成讲题回答，返回生成器（逐块输出）"""
    messages = [{"role": "system", "content": "你是「小学数学可视化教学专家」, 兼具特级教师的解题逻辑与画SVG图的适配经验"},
                {"role": "user", "content": PROMPT_PAINTER.replace("####QUESTION_INPUT####", user_message)},
                ]
    print(messages)
    try:
        stream = teach_client.chat.completions.create(
            model=teach_MODEL_NAME,
            messages=messages,
            max_tokens=32000,
            stream=True,
            stream_options={"include_usage": True},
            extra_body={"thinking": {"type": "disabled"}},
        )
        # 流式输出，控制打字机速度
        for chunk in stream:
            # 捕获usage信息（最后一个chunk会包含）
            if hasattr(chunk, "usage") and chunk.usage is not None:
                usage_info = chunk.usage
                print("#" * 128)
                print(usage_info.model_dump())
                yield str(usage_info.model_dump())
            if hasattr(chunk, "choices") and len(chunk.choices) > 0:
                if chunk.choices[0].delta.content is not None:
                    yield chunk.choices[0].delta.content
                    time.sleep(0.005)
    except Exception as e:
        error_info = f"""
        <div style="padding:16px;border-radius:12px;margin:8px 0;background:#fff2f2;border:1px solid #ffccc7;">
            <h4 style="color:#f5222d;margin:0 0 8px 0;">❌ 模型调用失败</h4>
            <p style="color:#333;margin:4px 0;">错误信息：{str(e)}</p>
            <p style="color:#666;margin:4px 0;font-size:12px;">请检查API密钥、部署地址或模型名称是否正确</p>
        </div>
        """
        print(f"API异常详情：{traceback.format_exc()}")
        yield error_info


# 流式分离教学内容和绘图指令
def extract_fields_stream(current_text):
    """
    流式分离教学内容和绘图指令
    Args:
        current_text: str, 模型返回的原始内容
    Returns:
        content_teach: 讲题内容
        content_draw: 绘图指令
    """
    current_text = current_text.strip()
    current_text_sp = current_text.split("【绘图指令】")

    content_teach = ""
    content_draw = ""
    if len(current_text_sp) == 1:
        content_teach = current_text_sp[0]
    else:
        content_teach = current_text_sp[0]
        content_draw = current_text_sp[1].strip()
        # 过滤空的绘图指令
        if content_draw == "无":
            content_draw = ""

    return content_teach, content_draw


# -------------------------- 自适应高度的核心HTML模板 --------------------------
def render_adaptive_html(content: str):
    """生成带高度自适应JS的HTML模板"""
    return """
    <!-- 1. MathJax配置 -->
    <script src="https://cdn.jsdelivr.net/npm/mathjax@2.7.9/MathJax.js?config=TeX-MML-AM_CHTML"></script>
    <script type="text/x-mathjax-config">
        MathJax.Hub.Config({{
            tex2jax: {{inlineMath: [['$', '$'], ['\\\\(', '\\\\)']], 
            displayMath: [['$$', '$$'], ['\\\\[', '\\\\]']], processEscapes: true}},
            showProcessingMessages: false, 
            messageStyle: "none", 
            CommonHTML: {{ linebreaks: {{ automatic: true }} }},
            displayAlign: "center", // 公式居中但不挤压文字
            displayIndent: "0em"
            }}
            );

    </script>

    <!-- 2. 样式：取消固定高度，让内容自然流动 -->
    <!-- 2. 样式：深度隔离 + 保护文字/图标/SVG -->
    <style>
        /* 容器基础样式 */
        .paint-display {
            font-family: "SimSun", Arial, sans-serif;
            text-align: center;
            margin: 0;
            padding: 15px 15px;
            background-color: #f9f9f9;
            border-radius: 8px;
            box-sizing: border-box; /* 盒模型统一，避免padding撑高 */
            line-height: 1.5; /* 保证文字行高稳定 */
        }

        /* MathJax 样式隔离：仅影响公式，不干扰文字/图标 */
        .MathJax {
            vertical-align: baseline; /* 精准对齐（middle易偏移），替代middle */
            font-size: 1em !important; /* 继承父级字体大小，不突兀 */
            line-height: inherit !important; /* 继承行高 */
            max-height: none !important; /* 取消MathJax默认高度限制 */
        }
        .MathJax_CHTML {
            outline: none !important; /* 移除聚焦轮廓 */
            box-sizing: border-box !important;
        }

        /* SVG 自适应 + 保护图标不扭曲（核心修复） */
        svg {
            max-width: 100%;
            height: auto !important; /* 强制自适应，覆盖内联样式 */
            preserveAspectRatio: xMidYMid meet !important; /* 保持宽高比，不拉伸图标 */
            vertical-align: middle !important; /* 图标与文字垂直居中对齐 */
            flex-shrink: 0; /* 弹性布局下不被压缩 */
            fill: currentColor; /* 图标继承文字颜色（线条图标友好） */
            stroke: currentColor; /* 线条图标颜色继承 */
            min-height: 1em; /* 防止图标被压缩到消失 */
        }
        /* 线条图标/内联图标保护 */
        .icon, i[class*="icon-"], svg.icon {
            width: 1em; /* 图标尺寸与文字大小匹配 */
            height: 1em;
            margin: 0 0.2em; /* 与文字保留间距 */
            display: inline-block; /* 稳定布局 */
        }

        /* 文字保护：避免被SVG/MathJax干扰 */
        p, span, div:not(.MathJax) {
            text-align: left;
            margin: 8px 0;
            font-size: inherit !important; /* 禁止被MathJax覆盖 */
            color: inherit !important;
            white-space: normal; /* 文字自动换行，不被SVG挤压 */
        }

        /* iframe 高度过渡：避免抖动 */
        iframe {
            transition: height 0.2s ease;
            border: none; /* 移除边框干扰 */
        }
    </style>

    <!-- 3. 绘图内容容器 -->
    <div id="content-container" class="paint-display">
        ###{{content}}###
    </div>

    <!-- 4. 核心：动态计算高度的JS -->
    <script>
        // 计算内容实际高度并设置iframe高度
        function adjustHeight() {{
            const container = document.getElementById('content-container');
            const actualHeight = container.scrollHeight + 40; // 加40px留白，避免内容贴边
            window.parent.document.querySelector('iframe[srcdoc*="content-container"]').style.height = actualHeight + 'px';
            console.log("自适应高度更新为：", actualHeight, "px");
        }}

        // 初始加载+MathJax渲染后都触发高度调整
        window.onload = function() {{
            setTimeout(adjustHeight, 200); // 初始内容加载后
            if (window.MathJax) {{
                MathJax.Hub.Queue(["Typeset", MathJax.Hub, adjustHeight]); // 公式渲染后重算
            }}
        }};
    </script>
    """.replace("###{{content}}###", content)


# ===================== Streamlit 页面配置 =====================
st.set_page_config(
    page_title="绘图老师V2-可视化讲题",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 自定义CSS样式
st.markdown("""
<style>
/* 全局容器 */
.stApp {
    max-width: 1200px;
    margin: 0 auto;
    padding: 1rem;
}

/* 聊天气泡样式 */
.stChatMessage {
    padding: 1rem;
    border-radius: 12px;
    margin-bottom: 0.8rem;
    box-shadow: 0 1px 2px rgba(0,0,0,0.05);
}
.stChatMessage.user {
    background-color: #e6f7ff;
}
.stChatMessage.assistant {
    background-color: #f0f8ff;
}

/* 输入框样式 */
.stTextArea textarea {
    border-radius: 10px;
    padding: 12px 15px;
    border: 1px solid #f0f5ff;
    font-size: 14px;
    resize: vertical;
}

/* 按钮样式 */
.send-btn {
    background-color: #1890ff !important;
    color: white !important;
    border-radius: 10px !important;
    padding: 8px 20px !important;
}
.clear-btn {
    background-color: #f5222d !important;
    color: white !important;
    border-radius: 10px !important;
    padding: 8px 20px !important;
}

/* MathJax适配 */
.mathjax-container * {
    box-sizing: border-box;
}
</style>
""", unsafe_allow_html=True)


# ===================== 初始化Session State =====================
if "teach_content" not in st.session_state:
    st.session_state.teach_content = "<div style='text-align:center;color:#666;'>点击发送后展示讲题内容</div>"

if "paint_content" not in st.session_state:
    st.session_state.paint_content = "<div >等待生成讲解绘图...</div>"

# ===================== 页面标题 =====================
st.title("绘图老师V2-可视化讲题")
st.caption("底部流式讲解 | 右侧JS绘图")
st.divider()
# ===================== 左右分栏布局 =====================
left_col, right_col = st.columns([0.4, 0.6], gap="large")

# 左栏 左上方输出展示区 + 输入交互
with left_col:
    st.subheader("💬 讲解展示区")

    user_input = st.text_area(
        label="输入",
        placeholder="请输入数学问题（如：甲、乙两车相向而行，在距中点9千米处相遇，求两地距离）",
        height=128,
        # width=512,
        key="user_input_text",
        # value=""
        value="小明从家去学校，3 分钟走了 150 米，再走 50 米就到了中点，从家到学校一共有多少米？",
    )
    # 按钮行
    btn_col1, btn_col2 = st.columns([0.1, 0.1])
    with btn_col1:
        send_btn = st.button("发送", use_container_width=True, key="send", type="primary")
    with btn_col2:
        clear_btn = st.button("清空", use_container_width=True, key="clear")

# 右栏：绘图展示区
with right_col:
    st.subheader("📊 绘图展示区")
    components.html(render_adaptive_html(st.session_state.paint_content),
                    height=386,
                    width=1024,
                    scrolling=False,
                    )

# ===================== 交互逻辑处理 =====================
# 清空按钮逻辑
if clear_btn:
    st.session_state.teach_content = "<div '>等待生成讲题板书...</div>"
    st.session_state.paint_content = "<div '>等待生成讲解绘图...</div>"
    st.rerun()

# 发送按钮逻辑
if send_btn and user_input.strip():
    input_text = user_input.strip()
    # 创建助手消息的占位符
    with st.chat_message("assistant"):
        teach_placeholder = st.empty()
        paint_placeholder = st.empty()

    count_step_global = 1
    partial_message = ""
    partial_paint = '<svg viewBox="0 0 600 240" style="width: 100%; height: auto;" xmlns="http://www.w3.org/2000/svg" text-anchor="middle">'
    partial_board = "【板书】\n"
    partial_teach = ""
    batch_size = 256

    for chunk in stream_ai_teach_response(input_text):
    # for chunk in output:
        partial_message += chunk
        count_step = partial_message.count("### 步骤")
        if count_step > count_step_global and count_step > 1:
            print(partial_message)
            print("#" * 128)
            print("\n\n\n")
            count_step_global += 1
            partial_message_step = partial_message.split("### 步骤")
            partial_message_step_2 = partial_message_step[-2]
            partial_message_sp = re.split("【", partial_message_step_2)
            resp_dict = {}
            for pmp in partial_message_sp:
                keys = ["讲解】", "提问】", "板书】", "绘图】"]
                for idx, key in enumerate(keys):
                    if pmp and key in pmp:
                        pmp_sp = pmp.split(key)
                        value = "".join(pmp_sp[1:])
                        resp_dict[key.replace("】", "")] = value.replace("```", "").strip().strip("无")

            ### step
            partial_board += resp_dict.get("板书").strip() + "\n"
            ai_guide = "【讲解】" + resp_dict.get("讲解")
            imageDraw = resp_dict.get("绘图")
            flagDraw = False
            if len(imageDraw.strip()) > 5 and imageDraw.strip() != "无":
                partial_paint += imageDraw
                flagDraw = True
            if flagDraw:
                partial_teach_step = ai_guide + "\n\n<div>\n" + partial_paint + "\n</svg>\n<div>\n\n"
            else:
                partial_teach_step = ai_guide
            partial_teach += "<br><br>\n\n" + copy.deepcopy(partial_teach_step)
            if partial_board.strip() != "【板书】":
                partial_teach_temp = partial_teach + partial_board
            else:
                partial_teach_temp = partial_teach
            print(partial_teach_temp)
            print("#" * 128)
            print("\n\n\n")
            teach_placeholder.markdown(partial_teach_temp, unsafe_allow_html=True)

    print(partial_message)
    print("#" * 128)
    print("\n\n\n")
    count_step_global += 1
    partial_message_step = partial_message.split("### 步骤")
    partial_message_step_2 = [p for p in partial_message_step if p.strip()][-1]
    partial_message_sp = re.split("【", partial_message_step_2)
    resp_dict = {}
    for pmp in partial_message_sp:
        keys = ["讲解】", "提问】", "板书】", "绘图】"]
        for idx, key in enumerate(keys):
            if pmp and key in pmp:
                pmp_sp = pmp.split(key)
                value = "".join(pmp_sp[1:])
                resp_dict[key.replace("】", "")] = value.replace("```", "").strip().strip("无")

    partial_board += "\n" + resp_dict.get("板书", "").strip() + "\n"
    partial_board.strip()

    ai_guide = "【讲解】" + str(resp_dict.get("讲解", ""))
    imageDraw = resp_dict.get("绘图")
    flagDraw = False
    if len(imageDraw.strip()) > 5 and imageDraw.strip() != "无":
        partial_paint += imageDraw
        flagDraw = True

    if flagDraw:
        partial_teach_step = ai_guide + "\n\n<div>\n" + partial_paint + "\n</svg>\n<div>\n\n"
    else:
        partial_teach_step = ai_guide
    partial_teach += "<br><br>\n\n" + copy.deepcopy(partial_teach_step)
    partial_board = "\n" + partial_board
    partial_teach_temp = partial_teach + "\n\n" + partial_board.replace("\n", "<br>")
    print(partial_teach_temp)
    print("#" * 128)
    print("\n\n\n")
    teach_placeholder.markdown(partial_teach_temp, unsafe_allow_html=True)

    st.session_state.paint_content = partial_teach_temp
    print("\n----###################-------\n")
    st.rerun()

