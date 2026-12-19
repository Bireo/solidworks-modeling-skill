<div align="center">

<img src="./assets/hero-banner.svg" alt="solidworks-modeling skill banner" width="100%" />

<p>
  <a href="./README.md"><strong>English</strong></a> ·
  <a href="./README_zh.md"><strong>简体中文</strong></a>
</p>

<p>
  <img src="https://img.shields.io/badge/SolidWorks-2020--2026_COM-0284C7?style=flat-square&logo=dassaultsystemes&logoColor=white" alt="SolidWorks COM" />
  <img src="https://img.shields.io/badge/国标规范-GB%2FT_4458_%C2%B7_10609.2-10B981?style=flat-square" alt="GB Standards" />
  <img src="https://img.shields.io/badge/强制门禁-6_大硬性验收-6366F1?style=flat-square" alt="6 Mandatory Gates" />
  <img src="https://img.shields.io/badge/Python-3.10%2B_%C2%B7_pywin32-F59E0B?style=flat-square&logo=python&logoColor=white" alt="Python pywin32" />
  <img src="https://img.shields.io/badge/License-MIT-64748B?style=flat-square" alt="MIT License" />
</p>

**高标准 SolidWorks 全流程建模 Agent Skill 与确定性 Python COM 工具箱（`sw_kit.py`）。通过全英文强指令 SOP + 6 大不可跳过强制门禁 + 12 项底层 COM 避坑封装，让任意级别模型都能稳定交付 100% 完全定义真人风格草图、真物理拖动零干涉装配体、国标 GB/T 4458 工程图与异地可打开便携压缩包。**

</div>

---

## 一键安装完整版（4 种方式任选）

以下所有方式均安装**完整版技能包**（`SKILL.md` + `scripts/sw_kit.py` + `references/pitfalls.md`）：

### 方式一 · 模型一句话指令一键安装（最推荐）

直接把下面这句话发给 **Antigravity / Claude Code / Codex / Cursor**，AI 自动拉取、部署、装依赖并自检：

```text
请从 https://github.com/Bireo/solidworks-modeling-skill 一键安装完整版 solidworks-modeling skill 到全局目录（执行 install.ps1 或 install.py），并运行 sw_kit.probe_environment() 完成环境自检。
```

### 方式二 · Windows PowerShell 一行命令安装

```powershell
# 默认安装到 Antigravity 全局技能目录 (~/.gemini/config/skills/solidworks-modeling) 并自动检查 pywin32 与 SW COM
irm https://raw.githubusercontent.com/Bireo/solidworks-modeling-skill/main/install.ps1 | iex
```

一次性安装到**全部主流 AI 客户端**（Antigravity + Claude Code + Codex + Cursor）：

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/Bireo/solidworks-modeling-skill/main/install.ps1))) -Target all
```

### 方式三 · Agent Skills CLI / 离线压缩包安装

```bash
# Agent Skills 生态命令行
npx skills add Bireo/solidworks-modeling-skill

# 或解压 Release 离线包后运行
python install.py --target all --probe
```

---

## 核心架构：6 大不可跳过硬性质量门禁

<img src="./assets/pipeline-gates.svg" alt="6-Gate SolidWorks Pipeline" width="100%" />

本 Skill 将 `SKILL.md` 以**全英文强指令**撰写以最大化低级模型遵循准确率，同时将所有易错底层逻辑下沉到 `scripts/sw_kit.py`，形成严密的 **6 门禁闭环**：

| 门禁 | 触发时机 | 硬性验收指标（任一不通过即阻断返工） | 自动化执行器 |
| :--- | :--- | :--- | :--- |
| **Gate 0** | 充分理解需求后、动笔前 | **强制交互式追问访谈**：完整拆解图纸并探测本机模板后，必须调用 `ask_question` 逐分支与用户对齐交付范围、可选工艺、标题栏署名、打包格式与路径，未对齐禁止建第一个零件。 | `SKILL.md` Phase 0 + `probe_environment()` |
| **Gate 1** | 每个 `.SLDPRT` 完成 | **零容忍草图完全定义**：全部草图严格满足 `ConstrainedStatus == 3`（全黑无 `(-)` 欠定义）、特征错误码 = `0`、包围盒/孔坐标/孔径/体积误差 `< 0.01 mm`。 | `sw_kit.check_part_health()` |
| **Gate 2** | 全流程贯穿 | **全程真人化脱敏（零 AI 味）**：原点中心矩形、构造矩形/中心线对称、`sgSAMELENGTH` 相等约束、底边模型边线垂直标高、重复件共用同一 `.SLDPRT`、配合名本地化（`限制距离1`）、工程图纯数字阶梯标注。 | `SKILL.md` + `sw_kit.py` |
| **Gate 3** | `.SLDASM` 装配完成 | **物理拖动与零干涉实测**：配合 0 错 0 警告、实体干涉 = `0`；调用 `IDragOperator` 以 `1 mm` 步进实测双向极限超程阻挡（`blocked == True`）与非自由度方向 `0.00 mm` 漂移，测试后复归标准中点位保存。 | `check_mate_errors()` + `check_interferences()` + `drag_component_steps()` |
| **Gate 4** | `.SLDDRW` 出图完成 | **国标工程图 + PNG 视觉自检**：严格遵循 **GB/T 4458**（A3 横向第一角 1:1 三视图 + 隐藏线 + 中心线 + 无交叉序号）与 **GB/T 10609.2**（表头在下、自下而上紧贴标题栏、绑定国标材料牌号）；**强制导出 PNG 并用 `read_file` 目视复核**。 | `setup_gb_bom()` + `add_balloon_at_point()` + PNG 视觉复核 |
| **Gate 5** | 最终打包交付前 | **双必问 + 锁文件清零 + 异地便携实测**：打包前**必须询问打包格式与保存路径（未回答默认自动创建并保存到 `D:\装配`）**；关闭全部文档确认 `~$` 锁文件 = 0；解压到异地临时目录实测 `GetDependencies2` 100% 同目录解析且 `err == 0`。 | `resolve_output_dir()` + `pack_and_verify_portability()` |

---

## 工程效果对比：普通 AI 盲写 vs `solidworks-modeling`

| 维度 | 普通 AI 直接调用 API | 使用 `solidworks-modeling` Skill |
| :--- | :--- | :--- |
| **草图质量** | 大量蓝色欠定义线（`Status=2`）、硬坐标画圆、`sgEQUAL` 静默失效 | **100% 全黑完全定义（`Status=3`）**、构造对称、`sgSAMELENGTH`、底边垂直标高 |
| **模型面草图** | 非基准面画孔极易轴向打反或镜像错位 | `m2s_pt()` / `m2s_vec()` 16 元矩阵精确映射局部轴向 |
| **装配运动** | 假固定或 `LimitDistance1` 英文露馅、未测真实极限阻挡 | 真 1-DOF 物理配合、中文本地化 `限制距离1`、`IDragOperator` 1 mm 步进双端阻挡 + 0 干涉 |
| **国标工程图** | 视图被自动缩成 1:2、序号压字交叉、材料显示英文库名 | 锁死 1:1 第一角三视图、链式坐标拾边、零交叉序号、自下而上国标明细表（`Q235 / 45 钢 / 6061 铝合金`）、PNG 目视把关 |
| **交付可靠性** | 残留 `~$` 锁文件、混入脚本、换电脑打开引用断裂 | 零锁文件干净归档 + 异地临时目录解压打开 100% 同目录解析实测 |

---

## `sw_kit.py` 核心函数速查

完整源码见 [`skills/solidworks-modeling/scripts/sw_kit.py`](./skills/solidworks-modeling/scripts/sw_kit.py)，全部避坑细节见 [`skills/solidworks-modeling/references/pitfalls.md`](./skills/solidworks-modeling/references/pitfalls.md)：

- **COM 桥接**：`get_sw()`、`cv()`、`vt_nothing()`、`sw_array()`、`probe_environment()`、`disable_dim_popup()`、`restore_dim_popup()`
- **零件与草图门禁**：`m2s_pt()`、`m2s_vec()`、`hv_constraint()`、`select_origin()`、`select_face_by_normal_and_coord()`、`select_bottom_edge_of_face()`、`set_circles_equal()`、`set_material_and_props()`、`check_part_health()`、`save_part_iso()`
- **装配与拖动门禁**：`set_transform()`、`find_planar_face()`、`find_cyl_face()`、`add_mate()`、`localize_limit_mate_names()`、`check_mate_errors()`、`check_interferences()`、`drag_component_steps()`
- **国标工程图门禁**：`get_asm_xforms()`、`m2v_pt()`、`get_view_edges_in_sheet()`、`pick_line_edge()`、`pick_circle_edge()`、`add_drw_dim()`、`setup_gb_bom()`、`add_balloon_at_point()`
- **打包与便携门禁**：`resolve_output_dir()`（默认 `D:\装配`）、`pack_and_verify_portability()`

---

## 运行环境要求

- **操作系统**：Windows 10 / 11
- **CAD 软件**：SOLIDWORKS 2020–2026（已于 SOLIDWORKS 2026 / Rev 34.0.0 国标模板全流程实测）
- **Python 环境**：Python 3.10+ 与 `pywin32`（`install.ps1` / `install.py` 自动检测并补装）
