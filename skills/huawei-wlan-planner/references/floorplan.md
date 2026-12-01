# 从草图制作 WLAN 规划底图

先记录实测边长、对应端点和方向。只有面积时，可按草图长宽比估算外框，标记为估算。保留客户确认的门洞与通道。区域色框、机房定位圈和 AP 图标应留在独立示意图，避免被识别成障碍物。若以统一房间尺寸修整手绘比例，调整后检查通道两侧的 AP 是否仍在原房间或通道内。

## 客户已有整套 CAD 时

先做[客户图纸审查与澄清](customer-cad.md)，再从已核实的楼层副本中提墙。对双线墙核实 Planner 是否将同一隔断算作两道障碍物。不能确认的材料或防火门位置用问题编号关联到该墙段。

## 输入与出图

`scripts/make_floorplan.py` 读取单层正交平面，支持矩形、L 形等无内洞、无自交的外轮廓。斜墙、弧墙、中庭孔洞、多建筑外框可在 CAD 中建模后按同一交付标准核验。JSON 坐标单位为米，最多三位小数。X 向右、Y 向上，原点由项目决定。外墙由顶点依序闭合，内墙逐段定义，已知门洞留出对应间隙。材质标识使用英文字母、数字和下划线。

把示例保存为项目目录的 `office.json`。外框 18 × 10 m，水平内墙有一道 1.0 m 门洞。

```json
{
  "units": "m",
  "exterior_material": "concrete",
  "outline": [[0, 0], [18, 0], [18, 10], [0, 10]],
  "walls": [
    {"material": "wood", "from": [0, 6], "to": [4, 6]},
    {"material": "wood", "from": [5, 6], "to": [9, 6]},
    {"material": "glass", "from": [9, 6], "to": [9, 10]}
  ]
}
```

从技能根目录运行，使用已通过 CAD 出图自检的 Python 3.9+ 和与其兼容的 `ezdxf`。可将 `python3` 换成已有项目虚拟环境的解释器。若本机缺少依赖，先说明缺项及已有 CAD 绘制路线，是否安装由用户决定。将下列路径替换为项目实际路径。输出目录必须为新目录，上级目录须已存在。

```sh
python3 scripts/make_floorplan.py /path/to/project/office.json /path/to/project/floor-v1
```

`walls.dxf` 使用毫米和模型空间 1:1 的 AutoCAD 2010 格式。每道墙只有一条 LINE，图层形如 `WALL_EXT_CONCRETE`、`WALL_INT_WOOD`。脚本重开文件校验单位、图层和全部墙端点。`preview.svg` 使用同一几何做等比例核对。示例应得到 7 条墙线，其中外墙 4、木隔断 2、玻璃隔断 1。

## 转成 DWG 并复核

可用 GNU LibreDWG 的 `dxf2dwg` 与 `dwg2dxf` 做转换。先按[本机工具检测](local-tools.md)核实当前环境的转换能力，采用已验证的工具路径。保留 DXF，并在新的交付目录生成 DWG。以下命令在该版输出目录内运行。

```sh
dxf2dwg --as r2000 -o walls.dwg walls.dxf
dwg2dxf -o check-roundtrip.dxf walls.dwg
```

也可在已安装的 AutoCAD 内打开 DXF 并另存 DWG。重新打开 DWG 或解析回转 DXF，比较模型空间中全部 LINE 的材质图层与端点集合（端点顺序可反转）、外框跨度及毫米单位。对上例应量得 18000 × 10000 mm，门洞 1000 mm，外墙与两类内墙共 7 条。二进制文件头和扩展名仅能识别容器。导入 Planner 后还要对同一对端点复尺，并将各墙层映射为实际材料。
