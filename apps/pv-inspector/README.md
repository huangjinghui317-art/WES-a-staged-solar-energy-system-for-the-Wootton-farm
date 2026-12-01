# WES · PV Inspector

一个 Blender 风格的光伏红外检测工作台。**上传、选区、分类、Grad-CAM 和报告导出均在浏览器本地完成**，无需 Python 后端、推理 API 或 API Key。

## 使用

```bash
python3 -m http.server 4173 --bind 127.0.0.1 --directory dist
```

打开 `http://127.0.0.1:4173`。不要直接双击 HTML：ES Modules、Web Worker 和模型加载需要 HTTP 服务。所有依赖与模型资源都包含在 `dist/`，没有 CDN 运行依赖。

1. 点击「导入图像」，或拖入 PNG / JPEG / WEBP / BMP；支持多图批量导入。
2. 小尺寸灰度组件图会建立整图选区。阵列图需要使用框选工具（R），或通过网格工具按实际行列划分组件。
3. 点击「分析当前组件」，或「运行全部」。查看原图、半透明叠加、纯热图、Sobel 边缘，也可拖动对比分隔线。
4. 右侧显示五类概率与异常评分。调整复核阈值、热图透明度和边界图层；底部表格选择组件、检查运行记录。
5. 导出完整 JSON 报告、Excel 可读 CSV 或当前 PNG 视图。

快捷键：V 选择、R 框选、H 平移、F 适应窗口、C 对比、Space 分析/停止、Delete 删除选区；滚轮缩放，双击适应窗口。

## 能力边界

模型来自 WES 的公开红外实验，适用于**已裁切/矫正的灰度红外单组件图**。普通可见光照片、彩色伪彩热像没有经过该模型的验证；检测到明显彩色输入时仅允许图像查看、选区与边缘预览，不生成误导性的红外缺陷结论。

分类：正常组件、电池片热斑、旁路二极管、组件离线、其他异常。异常评分为 `1 - p(Nominal)`；默认复核阈值 0.58。低分类置信度（最大类别概率 < 0.50）可额外标为复核。

组件框来自用户框选/网格，不是自动目标检测器。Grad-CAM 是相对分类证据，**不是温度、缺陷分割掩膜或故障确诊**。边缘图使用 Sobel 算子，也不是训练的缺陷分割模型。上传的阵列图应让每个选区只包含一块组件。需要现场复拍与电气证据确认维修决策。

## 实际模型

原始 17,129 参数 CompactCNN：

- 四组 `3×3 Conv → BatchNorm → ReLU`，通道 1→12→24→24→40；第 1/3 组之后 MaxPool。
- 输入 `1×40×24`，最终特征 `40×10×6`。
- 全局均值和最大池化拼接成 80 维，线性层输出 5 类。
- 归一化均值 0.6190041303634644，标准差 0.15427644550800323。
- 公共测试集 3,301 张组件图：准确率 80.34%，macro-F1 0.7292，异常 ROC-AUC 0.9570。

`dist/assets/model.json` 是原始 `cv/ir_model.pt` 权重的 Float32 导出。浏览器以原生 JavaScript 执行卷积、BN、池化、线性头和 softmax，通过 Web Worker 保持界面响应。没有预设结果、随机预测或“演示模式”替代推理；示例图也经过同一引擎。

对于 GAP+GMP+线性分类头，最后特征图的 Grad-CAM 通道权重有闭式解：

```text
alpha[k] = (W_mean[c,k] + W_max[c,k]) / (10*6)
CAM = ReLU(sum_k alpha[k] * feature[k])
```

将 10×6 原生激活图按 `align_corners=false` 的双线性规则插值到 40×24，然后单图归一化。模型在最终 ReLU 特征处取梯度，因此无需在浏览器实现整网反向传播。解释与原 PyTorch autograd 结果进行了数值核对。

## 验证

```bash
node tests/inference.test.mjs
```

不安装 Node 包即可运行。测试使用 6 张真实持出组件及原实验概率/热图，验证五类预测、固定阈值、方向变换与 Grad-CAM。最大概率误差约 `8.84e-7`，最大热图误差约 `7.75e-7`。

可选端到端浏览器测试：安装 Playwright 与 Chromium，并保持本地服务运行后执行：

```bash
npm install --no-save playwright
npx playwright install chromium
node tests/browser.test.mjs
```

覆盖真实 PNG 上传、批量分类、图层切换、对比、网格/框选/删除、记录、CSV 下载、彩色输入阻断和移动端溢出检查。

## 资源和隐私

- 最多 24 张图像/会话；单文件最大 20 MB，最大 3000 万像素。
- 解码后最长边超过 2000 px 时缩小到 2000 px，用于控制内存；报告选区坐标以工作图像为准，并记录原始尺寸。
- 图像和检测结果仅保存在当前标签页内存中。刷新/关闭会话会清空，不使用服务端图像存储、分析遥测或浏览器持久化存储。
- 模型与示例通过页面静态资源 GET 请求加载；用户图像不发送到服务器。
- JSON 导出包含选区、概率、异常评分、阈值、模型标识与时间；CSV 对公式开头的文本单元格作了转义。
- 可部署在任意支持 ES Modules/Web Worker 的静态托管服务上。`dist/` 是完整部署目录。

## 文件结构

```text
dist/
  index.html, style.css, app.js    工作台界面与交互
  inference.js                   CNN、Grad-CAM、预处理、Sobel
  model-worker.js                本地推理 Worker
  assets/model.json              原始权重的浏览器导出
  assets/IR_*.png                 6 张真实公开红外组件
scripts/export_model.py          受限读取原始项目 checkpoint 的导出脚本
tests/                          数值一致性与可选浏览器测试
```

重新导出权重（仓库根目录执行）：

```bash
python3 apps/pv-inspector/scripts/export_model.py \
  --checkpoint cv/ir_model.pt --metrics cv/metrics.json \
  --output apps/pv-inspector/dist/assets/model.json
```

导出器只允许该 checkpoint 的张量/存储重建类型；不进行任意 pickle 全局导入。

## 来源与许可

- [WES 原项目](https://github.com/huangjinghui317-art/WES-a-staged-solar-energy-system-for-the-Wootton-farm)：训练代码、原始权重、实验数据与公式。
- [Raptor Maps InfraredSolarModules](https://github.com/RaptorMaps/InfraredSolarModules)：真实红外组件图与源标签，MIT；样本 ID 保存在 `assets/samples.json`。
- [Grad-CAM, ICCV 2017](https://openaccess.thecvf.com/content_ICCV_2017/html/Selvaraju_Grad-CAM_Visual_Explanations_ICCV_2017_paper.html)：解释方法。

原创代码及 WES 模型权重 MIT；上游 Raptor Maps 许可全文见 `dist/assets/RaptorMaps-MIT.txt`。界面内的「模型信息」集中说明适用范围、评测与出处，避免在工作区四周堆积解释文字。
