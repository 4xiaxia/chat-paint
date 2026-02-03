# chat-paint
## 概述
- chat-paint, painter and teacher, Visual and Interactive AI Tutor of China.
- 可视化教学专家, 边讲边画边板书;
- V1仿ChatTutor实现;
- V2仿豆包老师实现;

### github地址
chat-paint-v1: [https://github.com/yongzhuo/chat-paint](https://github.com/yongzhuo/chat-paint)
chat-paint-v2: [https://github.com/yongzhuo/chat-paint](https://github.com/yongzhuo/chat-paint)

### ChatTutor
ChatTutor 是一个可视化和交互式 AI 教学工具，由 HugeCatLab 开发。可以实现AI老师边讲边画的功能。
- 用两个智能体模拟实现；
- 一个基于gpt-4的STEM-Agent（理工科导师），使用U(理解和识别问题)S(解决问题并验证解决方案)T(教学与展示)三阶段法讲题，在教学时在上面画画、写字和说明概念，生成绘图指令；
- 一个基于claude-sonnet-4.5的Painter-Agent（数学绘图师）；
- 定义了一种DSL语法规范，让Painter-Agent实现绘图、动画；

### 豆包老师
豆包老师是字节跳动在豆包爱学APP中正式推出的免费全学科沉浸式互动学习工具，采用动态板书演示，模拟线下教室教学场景，支持语音和文字双互动模式，可通过拍照、打字或语音提问。
- 目前猜测是用一个智能体实现的，表现为输入文本提问可以强制绘图;
- 绘图极简，通过逆向工程，可以发现豆包老师有如下特点;
  - 绘图是实时生成的, 很多题默认不画图(比如说非简单题), 但是用户交互让强制画图, 豆包老师也会画图;
  - 系统prompt防护并不严格, 其定义了一个黑板, 主要是支持线段图、矩形图等, 图形题基本也不行;
  - 豆包老师的画图风格是简洁, 能不画就不画, 例如基本没有大括号等;
  - 依旧会混乱、重叠、比例不对等, 但勉强能用;

## 一、样例展示
### 1.1  样例V1
<p align="center">
    <img src="picture_V1.png" width="480">
</p>

### 1.2 样例V2
<p align="center">
    <img src="picture_V2.png" width="480">
</p>


## 二、环境依赖
```
streamlit==1.33.0
openai==1.61.1
```

## 三、运行
### 3.1 安装环境
```
pip install -r requirements.txt
```

### 3.2 配置大模型
```README.md
默认使用的是teacher(Doubao-Seed-1.6); painter(Doubao-Seed-Code-1.6); 使用其他模型的话改一下openai的调用入参, Doubao独有的参数extra_body={"thinking": {"type": "disabled"}},; 
在config_llm.py文件里边配置teacher和painter的大模型URL、key和model_name等; 
```

### 3.3 启动服务
```
v1启动:
  streamlit run dynamic_terach_and_paint_once.py --server.port 8032 --server.headless true
V1体验:
  打开网址:   http://localhost:8032/

v2启动:
  streamlit run dynamic_teach_and_paint_multi.py --server.port 8036 --server.headless true
V2体验:
  打开网址:   http://localhost:8036/
```

## 四、技术原理
```
V1:
同ChatTutor, 两个LLM-Agent, 一个负责生成画图指令(teachAgent), 另外一个负责绘图(paintAgent), 不同的是ChatTutor使用的是(GPT4 + Claude-Sonnet-4.5), 这里采用的是Doubao-Seed-1.6; 

V2:
同豆包爱学, 一个Agent, 可以设置一个黑板, 可同时实现边讲边画边板书, 这样速度更快; 绘图使用的是JavaScript的SVG, 大模型这里采用的是Doubao-Seed-1.6; 
```

## 五、存在问题
- 更适合小学数学简单题, 特别是线段图; 图像题和复杂图讲解等适配得不好;
- 绘图混乱, 图片、文字等重叠, 超出展示框等问题;
- 重点地方绘图讲解偏差;

## 六、参考
- ChatTutor：[https://github.com/HugeCatLab/ChatTutor](https://github.com/HugeCatLab/ChatTutor)
- 豆包爱学：[豆包爱学](https://apps.apple.com/cn/app/%E8%B1%86%E5%8C%85%E7%88%B1%E5%AD%A6-%E8%B1%86%E5%8C%85%E6%97%97%E4%B8%8Bai%E6%95%99%E8%82%B2%E4%BA%A7%E5%93%81/id6469102455)
