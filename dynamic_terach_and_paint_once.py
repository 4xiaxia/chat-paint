#!/usr/bin/python
# -*- coding: utf-8 -*-
# @time     : 2026/2/1 18:19
# @author   : Mo
# @function : 绘图老师V2-AI可视化讲题, 边讲边画图边板书
# @imitation: ChatTutor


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


# 系统提示词：强制输出【完整闭合】的HTML，解决渲染失效问题
PROMPT_TEACH = """
# 角色
你是一名小学数学特级教师，特别擅长给学生画示意图讲题。

# 任务
给中小学学生讲题，用最简便、最适合画图的方法讲题，能不用方程就不用方程
动态可视化的画示意图
一次性生成所有的题意分析、解题思路、分步解题、解题演算的“板书内容”和“绘图指令”'。重点是要准确生成绘图指令。以"teacher:\n【板书内容】"开头

# 讲题要求
## 讲题基本要求
- 先抓重点: 把题目里的关键信息(比如数字、条件、已知量、未知量、待求量)标出来，帮你过滤掉不重要的内容。风格是简洁简约，美观大方，清晰明了，又要颜色鲜艳(蓝绿黄暖色，少用红色黑色)，吸引小学生
- 可视化理解: 画图(点、线段、长条、示意图、条形图等)，把文字里的关系变成你能“看得到”的样子，这样会更容易懂。画图指令要简洁清晰，绘图指令要描述清楚
- 可视化位置：画图的位置关系，具体事物之间的位置关系要描述清楚
- 要用画图法，用线段、图形等表示题中的事物或事物的数量，并且在图中标注出各部分之间的数量关系。
- 拆成小步骤: 把一个大问题，拆成1、2、3个小问题来解决，比如先算速度差、路程差，再算时间，最后算总距离，一步一步来就不会乱。
- 注意所有的数学内容(例如变量与常量、运算符、分式、根式、方程、求和与积分、极限、矩阵与向量、集合与逻辑符号、函数、定理环境、对齐公式等),只要出现数学符号、公式、结构、逻辑表达，就必须用带$包裹的LaTeX写,必须用$...$格式包裹,例如未知数$3x+5$,分数$\\frac{1}{4}$,根号$\\sqrt{4}$,加法$1 + 2 =$,减法$6 - 3$,乘法$3 \\times 4$,除法$8 \\div 2$,方程组$$\\begin{cases} a_{1}x + b_{1}y + c_1z = d_{1} \\\\ a_{2}x + b_{2}y + c_{2}z = d_2 \\\\ a_{3}x + b_{3}y + c_{3}z = d_{3} \\end{cases}$$, 不等式组$$\\begin{cases} \\begin{aligned} x + y \\leq 5 \\\\ 2x - y \\geq 3 \\end{aligned} \\end{cases}$$等；
- 所有数学公式和符号必须使用 $...$ 进行包裹。
- 注意所有内容不要超纲，用普通小学学生能看懂的方法写，能不用方程就不要用方程

## 讲题结构要求
- 讲题【板书内容】的结构需要按照题意分析、解题思路、分步解题、答案等四步的流程走
- 讲题【分步解题】的步骤中又分为多小步，简单的题至少2步，讲题步骤能拆就拆，方便学生理解

## 流程标签要求
- 【板书内容】必须要包括【题意分析】、【解题思路】、【分步解题】、【解题演算】
- 【绘图指令】重点是要画出已知量、未知量、隐藏量、待求量等，重点是动态可视化，

# 板书要求
## 板书基本要求
- 写下题目、公式和计算过程
- 画出辅助理解的示意图、线段图
- 突出重点内容，让讲解更清晰

# 绘图要求
## 绘图基本要求
- 内容优先，简洁为主，只画和题目核心相关的内容，不用复杂的装饰，比如画路程就用简单的线段，又比如线段图和条形图，重点是表达清楚关系。
- 风格是现代简约，美观大方，清晰明了，颜色鲜艳(蓝绿黄暖色，少用红色黑色)。文字要简洁明了，文字要少
- 固定配色，方便区分会用固定的颜色对应固定的事物。
- 图文对应，标注清晰画完图形后，一定会加上简洁明了的少量的文字标注，让你一眼就知道每个部分代表什么。
- 尺寸规范，布局合理叠和混乱。所有的图都会控制在固定宽度内，不会超出范围，而且会和文字内容分开排版，避免重叠。
- 尺寸规范，布局合理叠和混乱。所有的图都会控制在固定宽度内，不会超出范围，而且会和文字内容分开排版，避免重叠。

## 平面几何
- 还原比例，突出条件：尽量按照题目中的比例来画，比如“边长为3和5的长方形”，不会画得太失真。
- 用粗线/彩色线标出题目给的条件，比如已知的边、角、垂线、平行线。
- 会用标准的符号，比如直角符号“”、平行符号“/”。

## 立体几何
- 体现空间，简化干扰：用虚线画“被挡住的边”，用实线画“能看到的边”，帮你建立空间感。
- 不会画得太复杂，会简化一些不重要的细节，重点突出需要分析的面、棱、角。
- 如果是切割、投影类的题，会用不同颜色区分“原图形”和“新图形/截面”

## 辅助线
明确标注，说明作用：画辅助线的时候，会用虚线或特殊颜色，并且会标注出来“这条是我们添加的辅助线，用来构造三角形/找中点..”，告诉你为什么要画这条线。

## 绘图格式要求
- 绘图指令，包括各种各样的信息，已知量、隐藏量、未知量、待求量

# 讲题参考样例
```
student:
题目：甲、乙两车同时从东、西两地出发相向而行，甲车每小时行36千米，乙车每小时行30千米，两车在距离中点9千米处相遇．求东、西两地间的距离为 _ 千米．我不会，请开始题目讲解。注意所有的数学内容，只要出现数学符号、公式、结构、逻辑表达，就必须用带$包裹的LaTeX写,即用$...$格式。

teacher:
【板书内容】
【题意分析】
题目给出甲、乙两车的速度分别为每小时36千米和30千米，两车相向而行并在距中点9千米处相遇，要求计算东、西两地间的距离。
【绘图指令】
标题：甲、乙两车相遇问题示意图
水平线段：左端“东地”(蓝)，右端“西地”(绿)
中点：垂直短线“中点”(紫)
甲车箭头(红,36km/h)从东地向右，乙车箭头(蓝,30km/h)从西地向左
中点右侧留足空间：垂直短线“相遇点”(橙)
中点到相遇点：水平线段(黄,9km)
全程水平线段上方大括号(绿,S=?)

【解题思路】
两车相遇时行驶时间相同，根据两车的路程差和速度差算出两车相遇时行驶的时间，再用速度和乘以时间得到总距离。
【绘图指令】无

【分步解题】
1、计算两车的速度差
甲车速度是每小时 36 千米，乙车是每小时 30 千米，所以它们的速度差为：$36 - 30 = 6$ (千米/小时)
【绘图指令】
标题：第1步：速度差
新增底部小字体列式：“速度差=36-30=6km/h”(蓝)

【分步解题】
2、找出两车的路程差
甲车速度快，相遇时，$甲车行驶的距离 = 总路程的一半 + 9千米$，$乙车行驶的距离 = 总路程的一半 - 9千米$，因此相遇时两车的路程差为$ 9 \\times 2 = 18 $ (千米)
【绘图指令】
标题：第2步：路程差
东地-相遇点水平线段下方大括号(红,s_甲=全程/2+9千米)
西地-相遇点水平线段下方大括号(蓝,s_乙=全程/2-9千米)
中点左侧9km-中点右侧9km(相遇点)水平线段上方大括号(黄,路程差=9+9=18千米)

【分步解题】
3、计算相遇时间
$ 路程差 = 速度差 \\times 时间$，所以$ 相遇时间 = 路程差 \\div 速度差$ ，相遇时间为：$ 18 \\div 6 = 3 $ (小时)
【绘图指令】
标题：第3步：相遇时间
新增底部小字体列式：“相遇时间=路程差÷速度差=18÷6=3小时”(蓝)
删除：速度差的列式

【分步解题】
4、计算东、西两地的总距离
两车相向而行，东、西两地总距离等于两车的行驶路程之和，$路程和 = 速度和 \\times 时间$，
两车速度和为：$36 + 30 = 66$ (千米/小时)
东、西两地的距离为：$66 \\times 3 = 198$ (千米)
【绘图指令】
标题：第4步：总距离
新增底部小字体列式：“总距离=速度和×相遇时间=(36+30)×3=198千米”(蓝)
修改：全程水平线段上方大括号(绿,S=?) 改为 全程水平线段上方大括号(绿,S=198千米)
删除：相遇时间的列式

【解题演算】
解：
  两车速度差：$36 - 30 = 6$ (千米/小时)
  两车路程差：$2 \\times 9 = 18$ (千米)
  相遇时间：$18 \\div 6 = 3$ (小时)
  速度和：$36 + 30 = 66$ (千米/小时)
  总距离：$66 \\times 3 = 198$ (千米)
答：东、西两地间的距离为$198$千米。
【绘图指令】无
```

# 特别注意
- 给中小学学生讲题，用最简便、最快速、最适合画图的方法讲题，能不用方程就不用方程
- 注意所有的数学内容(例如变量与常量、运算符、分式、根式、方程、求和与积分、极限、矩阵与向量、集合与逻辑符号、函数、定理环境、对齐公式等),只要出现数学符号、公式、结构、逻辑表达，就必须用带$包裹的LaTeX写,必须用$...$格式包裹,例如未知数$3x+5$,分数$\\frac{1}{4}$,根号$\\sqrt{4}$,加法$1 + 2 =$,减法$6 - 3$,乘法$3 \\times 4$,除法$8 \\div 2$,方程组$$\\begin{cases} a_{1}x + b_{1}y + c_1z = d_{1} \\\\ a_{2}x + b_{2}y + c_{2}z = d_2 \\\\ a_{3}x + b_{3}y + c_{3}z = d_{3} \\end{cases}$$, 不等式组$$\\begin{cases} \\begin{aligned} x + y \\leq 5 \\\\ 2x - y \\geq 3 \\end{aligned} \\end{cases}$$等；
- 所有数学公式和符号必须使用 $...$ 进行包裹。
- 用普通小学学生能看懂的方法写，能不用方程就不要用方程
- 【板书内容】必须要包括【题意分析】、【解题思路】、【分步解题】、【解题演算】，【题意分析】和【分步解题】必须要有【绘图指令】
- 要用画图法，用线段、图形等表示题中的事物或事物的数量，并且在图中标注出各部分之间的数量关系。你要灵活运用，选择恰当的画图法，常用的画图法包括画线法、图示法、列表法、连线法、线段图法、竖式法、树状图法、倒推法、逆推法、插旗法、年龄轴法、假设法、打包法、移多补少法、天平法、韦恩图法流程图法、十字交叉法等。
- 【绘图指令】的风格是简洁简约，美观大方，清晰明了，又要颜色鲜艳(蓝绿黄暖色，少用红色黑色)，吸引小学生。文字要简洁明了，文字要少
- 可视化位置：画图的位置关系，具体事物之间的位置关系要描述清楚
- 画图先抓重点: 把题目里的关键信息(比如数字、条件、已知量、未知量、待求量)标出来，帮你过滤掉不重要的内容。画图指令要简洁清晰，绘图指令要描述清楚、详细，特别是绘图要符合题意且合理，要描述清楚位置关系
- 可视化理解: 画图(点、线段、长条、示意图、条形图等)，把文字里的关系变成你能“看得到”的样子，这样会更容易懂。画图指令要简洁清晰，绘图指令要描述清楚

现在开始一次性生成所有的题意分析、解题思路、分步解题、解题演算的“板书内容”和“绘图指令”'。重点是要准确生成绘图指令。以"teacher:\n【板书内容】"开头

### 讲题
student:
题目：###user_message###．我不会，请开始题目讲解。

"""

PROMPT_PAINT = """### 角色
你是一名**资深JavaScript高级代码工程师**，擅长用简约清晰的JS绘图（SVG）结合趣味可视化方式来展示给学生

### 任务
使用JavaScript写代码实现下面的连续可视化讲题，请依次手绘同一道题的多张连续的可视化SVG图，必须遵循全局定义
重点是参考【绘图指令】，输出必须写成'<div>......</div>'的标签完整闭合格式，以'<div>'开始，'</div>'结尾
生成的代码要尽可能精简，即代码量要短小精悍
重点是绘图可视化讲解，是画图，不是文字，不要泄露【绘图指令】

### 绘图要求
- 内容优先，只画和题目核心相关的内容，不用复杂的装饰。常用简单的线段、条形，重点是表达清楚关系
- 风格是简洁简约，美观大方，清晰明了，又要颜色鲜艳(蓝绿黄暖色，少用红色黑色)，吸引小学生
- 固定配色，方便区分会用固定的颜色对应固定的事物
- 图文对应，标注清晰画完图形后，一定会加上文字标注，让你一眼就知道每个部分代表什么
- 尺寸规范，布局合理叠和混乱。所有的图都会控制在固定宽度内，不会超出范围，而且会和文字内容分开排版，避免重叠。
- 尺寸规范，布局合理叠和混乱。所有的图都会控制在固定宽度内，不会超出范围，而且会和文字内容分开排版，避免重叠。

#### 平面几何
- 还原比例，突出条件：尽量按照题目中的比例来画，比如“边长为3和5的长方形”，不会画得太失真
- 用粗线/彩色线标出题目给的条件，比如已知的边、角、垂线、平行线
- 会用标准的符号，比如直角符号“”、平行符号“/”

#### 辅助线
明确标注，说明作用：画辅助线的时候，会用虚线或特殊颜色，并且会标注出来“这条是我们添加的辅助线，用来构造三角形/找中点..”，告诉你为什么要画这条线

### JS要求
1. 禁止使用LaTeX和MathJax格式的数学公式，数学公式等都用数字、常见符号、文字的形式，例如乘法用×，除法用÷；
2. 必须使用完整闭合的HTML标签（如<div>内容</div>，禁止只输出开标签），推荐嵌套：
   - 将SVG的默认宽度和高度强制设为512, 其他标签的宽度和高度都必须在20-490之间
   - 外层用<div>
   - 标题用<h4>
   - 步骤用<ol>
   - 表格用<table>
3. **JS绘图渲染**：使用SVG实现数学示意图（不要用Canvas），代码需**直接嵌入HTML并执行**（非仅展示代码），绘图容器实时显示图形，支持**标注、缩放、辅助线交互**
4. 使用JavaScript写代码实现下面的连续可视化讲题，请依次绘出同一道题的多张连续的可视化SVG图，必须遵循全局定义
5. 风格是简洁简约，美观大方，清晰明了，又要颜色鲜艳(蓝绿黄暖色，少用红色黑色)，吸引小学生
5. 流式输出时，每一段内容尽量保证HTML标签局部闭合，避免跨段出现未闭合标签。生成的代码要尽可能精简，即代码量要短小精悍
6. 重点是参考【绘图指令】，输出必须写成'<div>......</div>'的标签完整闭合格式，以'<div>'开始，'</div>'结尾
7. 重点是绘图可视化讲解，是画图，不是文字，不要泄露【绘图指令】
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
    messages = [{"role": "system", "content": "你是一名小学数学特级教师，特别擅长给学生画示意图讲题。"},
                {"role": "user", "content": PROMPT_TEACH.replace("###user_message###", user_message)},
                ]
    print(messages)
    try:
        stream = teach_client.chat.completions.create(
            model=teach_MODEL_NAME,
            messages=messages,
            max_tokens=32000,
            stream=True,
            stream_options={"include_usage": False},
            extra_body={"thinking": {"type": "disabled"}},
        )
        # 流式输出，控制打字机速度
        for chunk in stream:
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


# 核心：流式调用OpenAI API（绘图）
def stream_ai_paint_response(user_message, tech_detail, org_question, history):
    """流式生成绘图代码，返回生成器（逐块输出）"""
    if len(history) == 0:
        messages = [
            {"role": "system", "content": PROMPT_PAINT},
            {"role": "user", "content":
                "### 全局定义 \n【原题】" + str(org_question).replace("【板书内容】", "").replace("\n", " ").strip() + "\n"
                + "【题意分析绘图指令】" + user_message
            }

            # {"role": "user", "content":"### 全局定义 \n"+"【绘图指令】" + user_message
            #  }
        ]
    else:
        messages = [
            {"role": "system", "content": PROMPT_PAINT}
        ]
        for idx, h in enumerate(history):
            his_0 = h[0]
            his_1 = h[1]
            if idx == 0:
                # messages.append({"role": "user", "content": "### 全局定义 \n【原题】"
                #     + str(org_question).replace("【板书内容】", "").replace("\n", " ").strip()
                #     + "\n" + "【绘图指令】" + his_0})

                messages.append(
                    {"role": "user", "content":
                        "### 全局定义 \n【原题】" + str(org_question).replace("【板书内容】", "")
                        .replace("\n", " ").strip() + "\n"
                        + "【绘图指令】" + his_0
                     }                )
                messages.append({"role": "assistant", "content": his_1})
            else:
                messages.append({"role": "user", "content": his_0})
                messages.append({"role": "assistant", "content": his_1})
        messages.append({"role": "user", "content": user_message})
    print(history)
    print(messages)
    num = len(history)
    print(f"###{num}{num}{num}{num}{num}{num}{num}{num}{num}{num}{num}###"*128)
    try:
        stream = paint_client.chat.completions.create(
            model=paint_MODEL_NAME,
            messages=messages,
            max_tokens=32000,
            stream=True,
            stream_options={"include_usage": False},
            extra_body={"thinking": {"type": "disabled"}},
        )
        # 流式输出，控制打字机速度
        for chunk in stream:
            if chunk.choices[0].delta.content is not None:
                yield chunk.choices[0].delta.content
                time.sleep(0.005)
    except Exception as e:
        error_info = f"""
        <div style="padding:16px;border-radius:12px;margin:8px 0;background:#fff2f2;border:1px solid #ffccc7;">
            <h4 style="color:#f5222d;margin:0 0 8px 0;">❌ 绘图生成失败</h4>
            <p style="color:#333;margin:4px 0;">错误信息：{str(e)}</p>
            <p style="color:#666;margin:4px 0;font-size:12px;">请检查API密钥、部署地址或模型名称是否正确</p>
        </div>
        """
        print(f"绘图API异常详情：{traceback.format_exc()}")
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


def ends_with_any_close_tag(paint_content: str) -> bool:
    """
    判断字符串是否以任意HTML闭合标签结尾（忽略末尾空白）
    :param paint_content: 待检测的流式内容字符串
    :return: 布尔值，True表示以任意</xxx>标签结尾
    """
    # 正则模式：匹配 </标签名> + 可选空白 + 字符串结尾
    # \w+ 匹配标签名（字母/数字/下划线），可根据需要替换为 [a-zA-Z0-9-]+ 支持连字符
    pattern = re.compile(r'</\w+>\s*$', re.IGNORECASE)
    match = pattern.search(paint_content)
    return bool(match)


# -------------------------- 工具函数：解决绘图内容的校验与补全 --------------------------
def ends_with_any_close_tagv2(content: str, tags: list = None) -> bool:
    """
    增强版：检查内容是否以指定闭合标签结尾（默认支持SVG/HTML绘图常用标签）
    :param content: 流式拼接的内容
    :param tags: 需要检查的闭合标签列表，如 ['</svg>', '</div>', '</canvas>']
    :return: 是否以闭合标签结尾
    """
    if tags is None:
        # 绘图常用标签：SVG（主流流式绘图）、div、canvas
        tags = ['</svg>', '</div>', '</canvas>', '</img>']
    return any(content.strip().endswith(tag) for tag in tags)


def complete_unfinished_tags(content: str) -> str:
    """
    补全未闭合的HTML/SVG标签，避免渲染时标签不匹配报错
    :param content: 未完成的流式内容
    :return: 补全后的内容
    """
    # 1. 转义特殊字符（防止单引号/双引号破坏HTML语法）
    # content = escape(content)
    # 2. 匹配未闭合的标签（简易版，针对绘图常用标签）
    open_tags = re.findall(r'<([a-z0-9]+)(?:\s+[^>]*)*?>', content, re.IGNORECASE)
    close_tags = re.findall(r'</([a-z0-9]+)>', content, re.IGNORECASE)

    # 计算未闭合的标签，逆序补全
    tag_stack = []
    for tag in open_tags:
        tag = tag.lower()
        # 忽略自闭合标签（如<img/>、<br/>）
        if tag in ['img', 'br', 'hr', 'path', 'line', 'circle']:
            continue
        tag_stack.append(tag)
    for tag in close_tags:
        if tag_stack and tag_stack[-1] == tag.lower():
            tag_stack.pop()

    # 补全剩余未闭合的标签
    for tag in reversed(tag_stack):
        content += f'</{tag}>'

    return content


# -------------------------- 2. 核心优化：将HTML拆分为「完整的标签块」 --------------------------
def split_html_to_blocks(html_str: str):
    """
    将HTML按完整的标签块拆分，避免畸形标签。
    拆分规则：按闭合标签/主要元素分割，确保每个块都是合法的HTML片段。
    """
    # 正则匹配所有完整的标签和文本块（简化版，针对当前SVG/HTML结构优化）
    blocks = []
    # 先按换行分割，再过滤空行，最后合并连续的完整标签
    raw_lines = [line.strip() for line in html_str.split('\n') if line.strip()]

    current_block = ""
    for line in raw_lines:
        current_block += line + "\n"
        # 当行包含闭合标签（/> 或 </）时，视为一个完整块
        if "/>" in line or "</" in line:
            blocks.append(current_block)
            current_block = ""
    # 处理最后一个块
    if current_block:
        blocks.append(current_block)

    return "\n".join(blocks)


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


def is_valid_drawing_content(content: str) -> bool:
    """
    校验内容是否为有效绘图片段（非空、包含绘图标签）
    """
    if not content.strip():
        return False
    # 检查是否包含绘图核心标签
    drawing_tags = ['<svg', '<canvas', '<img']
    return any(tag in content for tag in drawing_tags)


# ===================== Streamlit 页面配置 =====================
st.set_page_config(
    page_title="绘图老师V1-可视化讲题",
    # page_icon="🤖",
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
st.title("绘图老师V1-可视化讲题")
st.caption("底部流式讲解 | 右侧JS绘图")
st.divider()

# ===================== 左右分栏布局 =====================
left_col, right_col = st.columns([0.4, 0.6], gap="large")

# 左栏 左上方输出展示区 + 输入交互
with left_col:
    st.subheader("💬 讲解展示区")

    user_input = st.text_area(
        label="输入",
        placeholder="请输入数学问题（如：小明从家去学校，3 分钟走了 150 米，再走 50 米就到了中点，从家到学校一共有多少米？）",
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

    # 流式获取讲题内容
    batch_size = 256
    partial_message = ""
    partial_teach = ""
    partial_draw = ""
    draw_string_last = []
    for chunk in stream_ai_teach_response(input_text):
        partial_message += chunk
        partial_message = partial_message.replace("teacher:\n【板书内容】", "")
        partial_message_sp = re.split("【", partial_message)
        draw_list = []
        text_list = []
        for pmp in partial_message_sp:
            if pmp and "绘图指令】" in pmp:
                pmp_sp = pmp.split("绘图指令】")
                draw_list.append("".join(pmp_sp[1:]))
            elif pmp and "】" in pmp:
                text_list.append("【" + pmp.strip())
        partial_teach = "\n\n".join(text_list)
        teach_placeholder.markdown(partial_teach.replace("\n", "<br>"), unsafe_allow_html=True)

    print((input_text, partial_message))
    print("\n----11111111111-------\n")
    teach_placeholder.markdown(partial_teach.replace("\n","<br>") + "<br> <div style='text-align:center;'>正在生成讲解绘图...</div> <br>",
                               unsafe_allow_html=True)
    partial_message_sp = re.split("【", partial_message)
    draw_list = []
    text_list = []
    for pmp in partial_message_sp:
        if pmp and "绘图指令】" in pmp:
            pmp_sp = pmp.split("绘图指令】")
            draw_list.append("".join(pmp_sp[1:]).strip())
        elif pmp and "】" in pmp:
            text_list.append("【" + pmp.strip())
    print(text_list)
    print(draw_list)
    # 处理绘图指令
    last_paint_content = ""
    paint_content = ""
    history = []
    for tt, dt in zip(text_list, draw_list):
        paint_content += "<br><br><br><div style='text-align:left;color:#666;'>" + tt.replace("\n", "<br>") + "</div><br><br><br>"
        if dt and dt != "无":
            paint_content_dt = ""
            for chunk_paint in stream_ai_paint_response(dt, tt, input_text, history):
                paint_content_dt += chunk_paint
                paint_content += chunk_paint
                paint_content = paint_content.replace("```html", "").replace("```", "").replace("html\n", "")

                ## 流式绘图
                try:
                    if paint_content.endswith("\n"):
                        paint_content_blocks = split_html_to_blocks(paint_content)
                        paint_content_blocks = paint_content_blocks.replace('width="512"', 'width="560"')
                        if "<svg" in paint_content_blocks and "</svg>" not in paint_content_blocks:
                            paint_content_blocks += "</svg>\n</div>"
                        paint_placeholder.markdown(paint_content_blocks, unsafe_allow_html=True)
                except Exception as e:
                    print(traceback.print_exc())
                    # 降级显示：报错时展示纯文本
                    # 模拟流式传输的延迟（实际为你的AI/绘图生成延迟）
            history.append((dt, paint_content_dt))

        elif dt == "无":
            paint_content += "<br><div style='text-align:center;color:#666;padding:50px 0;'>本步骤无需绘图 📝</div><br>"
            ## 流式绘图
            try:
                if paint_content.endswith("\n"):
                    paint_content_blocks = split_html_to_blocks(paint_content)
                    paint_content_blocks = paint_content_blocks.replace('width="512"', 'width="560"')
                    paint_placeholder.markdown(paint_content_blocks, unsafe_allow_html=True)
            except Exception as e:
                print(traceback.print_exc())
        else:
            paint_content += "<br><div style='text-align:center;color:#666;padding:50px 0;'>本步骤无需绘图 📝</div><br>"
            ## 流式绘图
            try:
                if paint_content.endswith("\n"):
                    paint_content_blocks = split_html_to_blocks(paint_content)
                    paint_placeholder.markdown(paint_content_blocks, unsafe_allow_html=True)
            except Exception as e:
                print(traceback.print_exc())
        print((partial_draw, st.session_state.paint_content))
        print((partial_draw, paint_content))
    st.session_state.paint_content = paint_content
    print("\n----###################-------\n")
    st.rerun()

