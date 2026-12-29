<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/hero-banner.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/hero-banner-light.svg" />
  <img src="./assets/hero-banner.svg" alt="solidworks-modeling skill banner" width="100%" />
</picture>

<p>
  <a href="./README.md"><img src="https://img.shields.io/badge/English-475569?style=flat-square" alt="English" /></a>
  <a href="./README_zh.md"><img src="https://img.shields.io/badge/%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-0284C7?style=flat-square" alt="简体中文" /></a>
</p>

<p>
  <a href="https://github.com/Bireo/solidworks-modeling-skill/releases"><img src="https://img.shields.io/github/v/release/Bireo/solidworks-modeling-skill?style=flat-square&label=Release&color=0284C7" alt="Latest Release" /></a>
  <a href="https://github.com/Bireo/solidworks-modeling-skill/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/Bireo/solidworks-modeling-skill/ci.yml?branch=main&style=flat-square&label=CI" alt="CI Status" /></a>
  <img src="https://img.shields.io/badge/SolidWorks-2020--2026_COM-0369A1?style=flat-square" alt="SolidWorks 2020-2026 COM" />
  <img src="https://img.shields.io/badge/GB%2FT-4458_%C2%B7_10609.2-059669?style=flat-square" alt="GB/T 4458 与 10609.2" />
  <img src="https://img.shields.io/badge/%E5%BC%BA%E5%88%B6%E9%97%A8%E7%A6%81-6_%E9%A1%B9-4F46E5?style=flat-square" alt="6 项强制门禁" />
  <img src="https://img.shields.io/badge/Python-3.10%2B-D97706?style=flat-square" alt="Python 3.10+" />
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-475569?style=flat-square" alt="MIT License" /></a>
</p>

<p>
  面向 SolidWorks 2020–2026 的 Agent Skill 与确定性 <code>pywin32</code> COM 工具库（<code>sw_kit.py</code>）。<br />
  通过 6 项硬性验收门禁，约束模型稳定产出 100% 完全定义草图、经 <code>IDragOperator</code> 实测的限位装配体、GB/T 4458 与 10609.2 A3 工程图及异地可打开压缩包。
</p>

<p>
  <a href="#安装">安装</a> ·
  <a href="#6-项强制门禁">6 项强制门禁</a> ·
  <a href="#普通-llm-与-solidworks-modeling-对比">效果对比</a> ·
  <a href="#sw_kitpy-参考">sw_kit.py</a> ·
  <a href="#已解决的-12-个-com-陷阱">12 个 COM 陷阱</a> ·
  <a href="#仓库结构">仓库结构</a> ·
  <a href="#运行要求">运行要求</a>
</p>

</div>

---

## 安装

以下三种方式均会安装完整技能目录（`SKILL.md`、`scripts/sw_kit.py`、`references/pitfalls.md`）。

### 1. Agent 对话指令安装（Antigravity / Claude Code / Codex / Cursor）

直接发送给当前使用的 AI 编程客户端：

```text
请从 https://github.com/Bireo/solidworks-modeling-skill 安装完整版 solidworks-modeling skill 到全局目录（运行 install.ps1 或 install.py），并执行 sw_kit.probe_environment() 完成环境探测。
```

### 2. Windows PowerShell 一行命令

```powershell
# 安装到 Antigravity 全局目录 (~/.gemini/config/skills/solidworks-modeling) 并检查 pywin32 与 COM
irm https://raw.githubusercontent.com/Bireo/solidworks-modeling-skill/main/install.ps1 | iex
```

一次性安装到全部支持的客户端目录（`Antigravity`、`Claude Code`、`Codex`、`Cursor`）：

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/Bireo/solidworks-modeling-skill/main/install.ps1))) -Target all
```

### 3. Agent Skills CLI 或 Python 离线安装

```bash
# Agent Skills CLI
npx skills add Bireo/solidworks-modeling-skill

# 本地克隆或解压 Release 归档后运行
python install.py --target all --probe
```

安装完成后，运行 [`examples/quickstart_part_check.py`](./examples/quickstart_part_check.py) 验证 SolidWorks COM 连接、国标模板、材料库与明细表模板：

```powershell
python examples/quickstart_part_check.py
```

---

## 6 项强制门禁

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/pipeline-gates.svg" />
  <source media="(prefers-color-scheme: light)" srcset="./assets/pipeline-gates-light.svg" />
  <img src="./assets/pipeline-gates.svg" alt="6 项强制门禁流水线" width="100%" />
</picture>

每个阶段必须通过对应自动校验，否则阻断进入下一阶段：

| 门禁 | 阶段 | 验收契约 | 自动执行器 |
| :--- | :--- | :--- | :--- |
| **Gate 0** | 建模前对齐 | 拆解图纸与尺寸规格，探测本机模板，并通过分步 `ask_question` 交互访谈锁定交付范围、可选工艺、标题栏信息、打包格式与保存路径，对齐前禁止建第一个文件。 | `SKILL.md` Phase 0 + `probe_environment()` |
| **Gate 1** | 零件建模 | 全部草图满足 `ConstrainedStatus == 3`（全黑完全定义，零 `(-)` 欠定义），所有特征 `GetErrorCode2 == 0`，包围盒、孔位坐标、孔径与体积误差在 `0.01 mm` 以内。 | `sw_kit.check_part_health()` |
| **Gate 2** | 全流程规范 | 工程建模规范：原点中心矩形、构造对称几何、`sgSAMELENGTH` 相等约束、底边模型边线垂直标高、重复件共用同一 `.SLDPRT`、配合名本地化（`限制距离1`）、工程图纯数字标注。 | `SKILL.md` + `sw_kit.py` |
| **Gate 3** | 物理装配 | 配合 0 错误 0 警告、实体干涉 = `0`；通过 `IDragOperator` 按 `1 mm` 步进拖动实测双向限位均触发超程阻挡（`blocked == True`），且非自由度轴漂移为 `0.00 mm`。 | `check_mate_errors()` + `check_interferences()` + `drag_component_steps()` |
| **Gate 4** | 国标工程图 | 遵循 **GB/T 4458**（A3 横向第一角投影、锁定 `1:1` 比例、隐藏线、中心线、零交叉序号）与 **GB/T 10609.2**（表头在下、紧贴标题栏自下而上生长的明细表、国标材料牌号），导出 PNG 并逐项目视复核。 | `setup_gb_bom()` + `add_balloon_at_point()` + PNG 目视检查 |
| **Gate 5** | 便携打包 | 打包前询问格式与保存路径（未指定时自动创建并默认保存到 `D:\装配`）；关闭全部文档确保 `~$` 锁文件 = `0`，仅归档干净 CAD 文件，解压至独立临时目录并断言 `GetDependencies2` 100% 本地解析（`err == 0`）。 | `resolve_output_dir()` + `pack_and_verify_portability()` |

> [!TIP]
> **为什么中小型模型也能稳定执行：** `SKILL.md` 采用结构化、编号明确的英文强指令编写，而所有易出错的 COM 调度、坐标变换矩阵与验收逻辑均下沉在 `sw_kit.py` 中。模型只需调用已验证的 Python 函数，不再凭记忆拼写易错的 `pywin32` 底层接口。

---

## 普通 LLM 与 solidworks-modeling 对比

| 维度 | 普通 LLM 直接写 COM 脚本 | `solidworks-modeling` |
| :--- | :--- | :--- |
| **草图定义度** | 大量蓝色欠定义线条（`ConstrainedStatus == 2`）、硬编码坐标、`sgEQUAL` 静默失效 | 每张草图强制验收 `ConstrainedStatus == 3`，使用构造对称、`sgSAMELENGTH` 与底边标高 |
| **非基准面草图** | 在模型实体平面打孔时极易轴向翻转或坐标系错位 | 使用 `m2s_pt()` / `m2s_vec()` 基于 16 元 `ModelToSketchTransform` 精确映射 |
| **装配运动与限位** | 固定假配合或未验证的英文 `LimitDistance1`，拖动时穿透或卡死 | 真 1-DOF 配合并本地化为 `限制距离1`，经 `IDragOperator` `1 mm` 步进限位与零干涉实测 |
| **二维工程图** | 视图被自动缩为 `1:2`、旋转件拾边失败、`AutoBalloon` 引线交叉压字、英文材料库名 | 锁死 `1:1` 第一角视图、链式 `asm_xform -> view_xform` 拾边、零交叉序号、自下而上国标明细表（`Q235` / `45 钢` / `6061 铝合金`）与 PNG 视觉复核 |
| **归档便携性** | 残留 `~$` 锁文件、夹杂临时 `.py` 脚本、换机打开装配体引用断裂 | 零锁文件平铺归档 + 跨目录解压 `GetDependencies2` 便携性自动断言 |
| **COM 稳定性** | 频繁触发 `pywin32` 0 参 `CDispatch`、`VARIANT` 空指针或尺寸弹窗阻塞 | 12 项已知 SolidWorks COM 陷阱已全部封装于 `sw_kit.py` |

---

## sw_kit.py 参考

[`skills/solidworks-modeling/scripts/sw_kit.py`](./skills/solidworks-modeling/scripts/sw_kit.py) 按 5 个模块提供 35 个常用封装：COM 桥接、草图与 Gate 1、装配与 Gate 3、国标工程图与 Gate 4、打包与 Gate 5。

<details>
<summary>展开按模块查看全部函数参考表</summary>

| 模块 | 函数清单 | 作用 |
| :--- | :--- | :--- |
| **COM 桥接** | `get_sw()`, `cv()`, `vt_nothing()`, `sw_array()`, `probe_environment()`, `disable_dim_popup()`, `restore_dim_popup()` | 解决 `pywin32` 0 参 `CDispatch` 差异、`VT_DISPATCH` 空对象传参、尺寸输入弹窗阻塞与本机模板探测 |
| **草图与 Gate 1** | `m2s_pt()`, `m2s_vec()`, `hv_constraint()`, `select_origin()`, `select_face_by_normal_and_coord()`, `select_bottom_edge_of_face()`, `set_circles_equal()`, `set_material_and_props()`, `check_part_health()`, `save_part_iso()` | 保障草图 `ConstrainedStatus == 3`、实体面局部坐标精确映射、`sgSAMELENGTH` 约束与零件几何验收 |
| **装配与 Gate 3** | `set_transform()`, `find_planar_face()`, `find_cyl_face()`, `add_mate()`, `localize_limit_mate_names()`, `check_mate_errors()`, `check_interferences()`, `drag_component_steps()` | 确定性拾面、`AddMate5` 的 `status == 1` 校验、干涉检查与 `IDragOperator` 步进拖动限位实测 |
| **国标工程图与 Gate 4** | `get_asm_xforms()`, `m2v_pt()`, `get_view_edges_in_sheet()`, `pick_line_edge()`, `pick_circle_edge()`, `add_drw_dim()`, `setup_gb_bom()`, `add_balloon_at_point()` | 链式世界坐标到图纸坐标映射、GB/T 10609.2 自下而上明细表与零交叉 GB/T 4458.2 零件序号 |
| **打包与 Gate 5** | `resolve_output_dir()`, `pack_and_verify_portability()` | 解析输出路径（默认 `D:\装配`）、校验零 `~$` 锁文件、归档交付物并执行跨目录解压依赖校验 |

</details>

---

## 已解决的 12 个 COM 陷阱

全部 12 项底层故障机理与 API 说明详见 [`skills/solidworks-modeling/references/pitfalls.md`](./skills/solidworks-modeling/references/pitfalls.md)，并在 `sw_kit.py` 中默认规避。

<details>
<summary>展开查看全部 12 个 SolidWorks COM 陷阱</summary>

1. **0 参 COM 调度崩溃**：`pywin32` 晚绑定对属性与无参 `CDispatch` 方法返回行为不一致，统一通过 `cv(obj, attr)` 调用。
2. **尺寸输入弹窗阻塞**：必须在 `try/finally` 中临时关闭 `swInputDimValOnCreate`（`toggle = 10`），避免模态弹窗卡死自动化脚本。
3. **`sgEQUAL` 静默失效**：SolidWorks API 要求对等径圆和等长线段使用 `"sgSAMELENGTH"` 而非 `"sgEQUAL"`。
4. **实体面中心矩形漂移**：在非基准平面创建中心矩形时，需将中心草图点与 `"Point1@原点"` 建立 `sgCOINCIDENT` 重合约束。
5. **模型面局部坐标系旋转**：禁止凭经验猜测模型面草图轴向，必须通过 `ModelToSketchTransform`（`m2s_pt()` / `m2s_vec()`）转换。
6. **斜向高度标注意外 `Status == 5`**：标注竖直高度必须拾取水平底边模型边线，不能用点到原点直接标高。
7. **配合返回码语义反转**：`AddMate5` 返回 `1` 表示 `swAddMateError_NoError`，返回 `0` 反而代表未知错误。
8. **`Select4` 参数个数不一致**：`IEntity.Select4` 接收 2 个参数，`IComponent2.Select4` 接收 3 个参数。
9. **限位配合被硬设矩阵绕过**：只有增量模式 `IDragOperator`（`DragMode=2`, `UseAbsoluteTransform=False`）才能验证真实求解器限位阻挡。
10. **工程图视图自动缩比**：必须在创建全部视图*之后*重新执行 `sh.SetScale(1, 1)` 并设置 `UseSheetScale = True`。
11. **工程图组件变换矩阵为 `None`**：应从装配体 `asm.GetComponents(False)` 读取真实 `Transform2`，而非依赖 `view.GetVisibleComponents()`。
12. **圆柱光轴序号引线乱飞**：在光轴外露图纸坐标处拾取 `SILHOUETTE`（类型 `3`）轮廓边，保证引线短直且不交叉。

</details>

---

## 仓库结构

```text
solidworks-modeling-skill/
├── README.md                                 # 英文主文档
├── README_zh.md                              # 中文文档（简体中文）
├── LICENSE                                   # MIT 许可证
├── CONTRIBUTING.md                           # 贡献与本地校验指南
├── SECURITY.md                               # 安全与本地 COM 执行说明
├── CODE_OF_CONDUCT.md                        # 行为准则（Contributor Covenant v2.1）
├── install.ps1                               # Windows PowerShell 安装脚本
├── install.py                                # 跨客户端 Python 安装与探测脚本
├── .github/
│   ├── workflows/ci.yml                      # 语法、目录结构、SVG 与链接检查
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── ISSUE_TEMPLATE/
├── assets/
│   ├── hero-banner.svg                       # 头图（深色主题）
│   ├── hero-banner-light.svg                 # 头图（浅色主题）
│   ├── pipeline-gates.svg                    # 6 门禁流程图（深色主题）
│   └── pipeline-gates-light.svg              # 6 门禁流程图（浅色主题）
├── examples/
│   └── quickstart_part_check.py              # 安装后最小环境探测示例
└── skills/
    └── solidworks-modeling/                  # Agent Skills 标准发现目录
        ├── SKILL.md                          # 英文强指令 6 门禁 SOP
        ├── scripts/
        │   └── sw_kit.py                     # SolidWorks COM 工具库
        └── references/
            └── pitfalls.md                   # 12 项 COM 陷阱与国标制图清单
```

---

## 运行要求

- **操作系统**：Windows 10 / 11
- **CAD 软件**：SOLIDWORKS 2020–2026（已于 SOLIDWORKS 2026 / Rev 34.0.0 国标模板完成实测）
- **Python 环境**：Python 3.10+ 与 `pywin32`（由 `install.ps1` / `install.py` 自动检测并安装）

---

## Star History

<div align="center">
  <a href="https://www.star-history.com/#Bireo/solidworks-modeling-skill&Date">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=Bireo/solidworks-modeling-skill&type=Date&theme=dark" />
      <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=Bireo/solidworks-modeling-skill&type=Date" />
      <img alt="Star History Chart" src="https://api.star-history.com/svg?repos=Bireo/solidworks-modeling-skill&type=Date" width="100%" />
    </picture>
  </a>
</div>

---

更多项目：[github.com/Bireo](https://github.com/Bireo) · [贡献指南](./CONTRIBUTING.md) · [安全策略](./SECURITY.md) · [MIT 许可证](./LICENSE)
