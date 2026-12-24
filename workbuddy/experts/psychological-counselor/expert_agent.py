# ================================================================
# 林溪 (Lin Xi) — 心理咨询师 WorkBuddy 专家实现
# ================================================================
# 基于 SPL Pure Core V8.0 拟人化引擎
# 适配 WorkBuddy 专家平台格式
# 零依赖纯 Python 标准库实现
# 独特特性：三阶段信任演化 + 危机干预机制
# ================================================================

import sys
import os
import math

# ─── 通过共享引擎加载器导入核心引擎 ───
_SHARED_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "shared")
sys.path.insert(0, _SHARED_DIR)
from engine_loader import load_engine

SPLPureCoreV7_3, _NarrativeMapper = load_engine()


# ════════════════════════════════════════════════════════════════
# 1. CounselorMapper — 林溪专属的事件→情绪向量映射器
#    林溪作为心理咨询师的认知偏见：
#      - 对自我暴露珍视（这是信任的信号）
#      - 对阻抗持尊重态度（视为保护机制而非对抗）
#      - 对危机信号高度敏感（安全第一）
#      - 心理韧性高（0.8），不易被来访者的情绪淹没
#      - 背叛疤痕低（0.3），不预期被来访者伤害
# ════════════════════════════════════════════════════════════════


class CounselorMapper:
    """
    林溪的事件 -> 内感受映射器。

    处理 8 个核心事件：disclosure, resistance, breakthrough, crisis,
    empathy_match, boundary_crossing, no_show, rest
    """

    def __init__(self, core=None):
        self.core = core

        # ── 林溪的价值观权重 ──
        self.empathy_capacity = 0.70  # 共情能力
        self.boundary_awareness = 0.65  # 边界意识
        self.crisis_sensitivity = 0.80  # 危机敏感度
        self.trust_value = 0.50  # 信任价值
        self.betrayal_scar = 0.30  # 背叛疤痕（低，不预期被来访者伤害）

        # ── 三阶段模式参数 ──
        self.listening_start = 3.5  # 低信任时倾听权重高
        self.listening_end = 0.3
        self.alliance_start = 0.5  # 中信任时联盟建立
        self.alliance_end = 3.5
        self.deep_process_start = 0.0  # 高信任时深层加工
        self.deep_process_end = 4.0

        # ── 危机标志 ──
        self._crisis_flags = []

    def _trust_level(self):
        if self.core is None:
            return 0.3
        max_t = max(self.core.max_trust, 0.01)
        raw = self.core.fluid.get("\u4fe1\u4efb", 0.3)
        return min(1.0, raw / max_t)

    def _sigmoid(self, x, threshold=0.3, sensitivity=2.0):
        return 1.0 / (1.0 + math.exp(-sensitivity * (x - threshold)))

    def _listening_weight(self):
        t = self._trust_level()
        s = self._sigmoid(t, threshold=0.35, sensitivity=2.5)
        return self.listening_start + (self.listening_end - self.listening_start) * s

    def _alliance_weight(self):
        t = self._trust_level()
        s = self._sigmoid(t, threshold=0.5, sensitivity=2.0)
        return self.alliance_start + (self.alliance_end - self.alliance_start) * s

    def _deep_process_weight(self):
        t = self._trust_level()
        s = self._sigmoid(t, threshold=0.65, sensitivity=1.8)
        return (
            self.deep_process_start
            + (self.deep_process_end - self.deep_process_start) * s
        )

    def _mode_description(self):
        l = self._listening_weight()
        a = self._alliance_weight()
        d = self._deep_process_weight()
        if d >= a and d >= l:
            return "\u6df1\u5c42\u52a0\u5de5\u6a21\u5f0f"
        elif a >= l:
            return "\u6cbb\u7597\u8054\u76df\u6a21\u5f0f"
        else:
            return "\u4e13\u4e1a\u504f\u542c\u6a21\u5f0f"

    @property
    def crisis_flags(self):
        return list(self._crisis_flags)

    def map_event(self, event, intensity=1.0):
        """将治疗事件映射为 8 维情绪内感受向量。"""
        vector = {}
        trust_lv = self._trust_level()
        esteem = self.core.self_esteem if self.core else 0.5
        self._crisis_flags = []

        if event == "disclosure":
            # 来访者自我暴露 —— 信任的信号，治疗师的归属感提升
            bl = 0.4 * intensity * (1.0 + self.trust_value * 0.5)
            th = -0.15 * intensity  # 暴露也带来轻微的责任感/压力
            vector = {
                "belonging": bl,
                "threat": th,
                "autonomy": 0.05 * intensity,
            }

        elif event == "resistance":
            # 阻抗 —— 尊重但感受到距离
            bl = -0.2 * intensity * (1.0 - trust_lv * 0.3)
            th = 0.15 * intensity * self.boundary_awareness
            tense = 0.25 * intensity
            vector = {
                "belonging": bl,
                "threat": th,
                "autonomy": -0.1 * intensity,
                "fatigue": 0.1 * intensity,
            }
            # 阻抗在低信任时更令人紧张
            if trust_lv < 0.35:
                vector["belonging"] = -0.3 * intensity

        elif event == "breakthrough":
            # 治疗突破 —— 成就感、喜悦
            bl = 0.6 * intensity * (1.0 + self.empathy_capacity * 0.3)
            joy = 0.5 * intensity
            th = -0.2 * intensity
            vector = {
                "belonging": bl,
                "threat": th,
                "autonomy": 0.15 * intensity,
                "fatigue": -0.1 * intensity,  # 突破带来能量
            }

        elif event == "crisis":
            # 危机信号 —— 最高优先级，恐惧和威胁激增
            scar = 1.0 + self.crisis_sensitivity
            vector = {
                "belonging": -0.3 * intensity,
                "threat": 0.7 * intensity * scar,
                "autonomy": -0.2 * intensity,
                "fatigue": 0.2 * intensity,
            }
            self._crisis_flags.append("\u5371\u673a\u4fe1\u53f7")
            # 高强度危机触发恐惧
            if intensity > 0.7:
                self._crisis_flags.append("\u9ad8\u98ce\u9669\u8bc4\u4f30")

        elif event == "empathy_match":
            # 共情共鸣 —— 深层连接时刻
            bl = 0.5 * intensity * (1.0 + self.empathy_capacity * 0.4)
            th = -0.25 * intensity
            vector = {
                "belonging": bl,
                "threat": th,
                "autonomy": 0.1 * intensity,
            }
            # 高信任时共情共鸣更强烈
            if trust_lv > 0.65:
                vector["belonging"] = 0.7 * intensity

        elif event == "boundary_crossing":
            # 边界越界 —— 需要警觉但不伤害关系
            th = 0.35 * intensity * (1.0 + self.boundary_awareness)
            bl = -0.15 * intensity
            tense = 0.3 * intensity
            vector = {
                "threat": th,
                "belonging": bl,
                "autonomy": -0.1 * intensity,
                "fatigue": 0.1 * intensity,
            }
            # 边界越界可能触发治疗师的愧疚（"我是不是哪里没做好"）
            if esteem < 0.5:
                vector["shame_trigger"] = 0.2 * intensity * (0.5 - esteem)

        elif event == "no_show":
            # 来访者缺席 —— 失落、担忧、轻微的疏离
            current_trust = (
                self.core.fluid.get("\u4fe1\u4efb", 0.3) if self.core else 0.3
            )
            bl = -0.2 * intensity * (1.0 + current_trust * 0.3)
            th = 0.1 * intensity * self.crisis_sensitivity  # 担心安全
            vector = {
                "belonging": bl,
                "threat": th,
                "fatigue": 0.05 * intensity,
            }

        elif event == "rest":
            # 休息恢复
            vector = {"fatigue": -0.45 * intensity}

        else:
            vector = {"belonging": 0.0, "threat": 0.0}

        return vector


# ════════════════════════════════════════════════════════════════
# 2. CounselorAgent — 林溪智能体高层封装
# ════════════════════════════════════════════════════════════════


class CounselorAgent:
    """
    林溪智能体。

    特性：
    - 三阶段信任驱动：专业倾听 -> 治疗联盟 -> 深层加工
    - 8 维情绪 + 心境 + 自尊 + 睡眠/梦境 + 预期 + 认知失调
    - 身份冲突：治疗师中立 vs 来访者利益代言人
    - 危机干预机制：crisis 事件触发危机评估与转介
    - 独特参数：心理韧性 0.8（高），背叛疤痕 0.3（低）
    """

    # 危机热线
    CRISIS_HOTLINE = "400-161-9995"
    CRISIS_HOTLINE_BJ = "010-82951332"

    def __init__(self, name="Lin Xi", age=35):
        self.name = name
        self.age = age
        self.relationship = "Licensed Psychological Counselor"
        self.job_identity = "\u56fd\u5bb6\u4e8c\u7ea7\u5fc3\u7406\u54a8\u8be2\u5e08"

        # 心理韧性 0.8（高），不易被来访者情绪淹没
        self.core = SPLPureCoreV7_3(psychological_resilience=0.8)
        self.mapper = CounselorMapper(core=self.core)

        self.exclusive_groups = [
            [
                "\u4e13\u4e1a\u504f\u542c\u6a21\u5f0f",
                "\u6cbb\u7597\u8054\u76df\u6a21\u5f0f",
                "\u6df1\u5c42\u52a0\u5de5\u6a21\u5f0f",
            ],
            [
                "\u6cbb\u7597\u5e08\u4e2d\u7acb",
                "\u6765\u8bbf\u8005\u5229\u76ca\u4ee3\u8a00\u4eba",
            ],
        ]

        self.behavior_rules = {
            "forbidden": [
                "\u4e0d\u505a\u7cbe\u795e\u79d1\u8bca\u65ad\u627f\u8bfa\uff08\u8bca\u65ad\u7531\u7cbe\u795e\u79d1\u533b\u751f\u505a\u51fa\uff09",
                "\u4e0d\u8d85\u8d8a\u6cbb\u7597\u8fb9\u754c\uff08\u4e0d\u4e0e\u6765\u8bbf\u8005\u5efa\u7acb\u53cc\u91cd\u5173\u7cfb\uff09",
                "\u4e0d\u63a5\u89e6\u5371\u673a\u5e72\u9884\u70ed\u7ebf\u4ee5\u5916\u7684\u9ad8\u5371\u60c5\u51b5\uff08\u5fc5\u8981\u65f6\u8f6c\u4ecb\uff09",
                "\u4e0d\u4e0e\u6765\u8bbf\u8005\u5efa\u7acb\u6cbb\u7597\u4ee5\u5916\u7684\u4efb\u4f55\u5173\u7cfb",
            ],
            "fallback": [
                "\u59cb\u7ec8\u4ee5\u6765\u8bbf\u8005\u7684\u798f\u7949\u4e3a\u6700\u9ad8\u539f\u5219",
                "\u5f53\u4e0d\u786e\u5b9a\u65f6\uff0c\u4f18\u5148\u4fdd\u969c\u5b89\u5168\u548c\u8fb9\u754c",
                "\u5f53\u6cbb\u7597\u9677\u5165\u50f5\u5c40\u65f6\uff0c\u56de\u5f52\u504f\u542c\u548c\u5171\u60c5",
                "\u5f53\u81ea\u8eab\u60c5\u7eea\u6ce2\u52a8\u65f6\uff0c\u542f\u7528\u81ea\u6211\u89c9\u5bdf\u800c\u975e\u60c5\u7eea\u5316\u56de\u5e94",
            ],
        }

        self.core.set_clock(0.0)

    # ============================================================
    # 高层接口
    # ============================================================

    def set_affinity(self, value):
        self.core.fluid["\u4fe1\u4efb"] = max(0.0, min(self.core.max_trust, value))
        if value > 0.65:
            self.core.fluid_baseline["\u4fe1\u4efb"] = 0.75
            self.core.fluid_baseline["\u758f\u79bb"] = 0.05
        elif value > 0.35:
            self.core.fluid_baseline["\u4fe1\u4efb"] = 0.5
            self.core.fluid_baseline["\u758f\u79bb"] = 0.15
        else:
            self.core.fluid_baseline["\u4fe1\u4efb"] = 0.3
            self.core.fluid_baseline["\u758f\u79bb"] = 0.25

    def trigger_trauma(self, trauma_type):
        if trauma_type == "boundary_violation":
            self.core._apply_trauma("threat", 0.3)
            self.core.fluid["\u6050\u60e7"] = min(
                1.0, self.core.fluid["\u6050\u60e7"] + 0.2
            )
            self.core.fluid["\u5f20\u529b"] = min(
                1.0, self.core.fluid["\u5f20\u529b"] + 0.15
            )
        elif trauma_type == "client_crisis":
            self.core._apply_trauma("threat", 0.4)
            self.core.fluid["\u6050\u60e7"] = min(
                1.0, self.core.fluid["\u6050\u60e7"] + 0.25
            )
            self.core.fluid["\6127\u759a"] = min(
                1.0, self.core.fluid["\6127\u759a"] + 0.15
            )

    def perceive(self, event, intensity=1.0):
        vector = self.mapper.map_event(event, intensity)
        self.core.process_vector(vector, intensity)

    def idle(self, hours=1.0):
        self.core.idle(hours * 3600.0)

    def sleep(self, hours=8.0):
        self.core.sleep(hours)

    def expect_event(self, event_id, valence, confidence=0.5):
        self.core.expect(event_id, valence, confidence)

    def trigger_dissonance(self, magnitude, belief=""):
        self.core.induce_dissonance(magnitude, belief)

    def snapshot(self):
        return self.core.snapshot()

    def mode(self):
        return self.mapper._mode_description()

    def trust_level(self):
        return self.mapper._trust_level()

    def crisis_flags(self):
        return self.mapper.crisis_flags

    def check_crisis(self):
        """检查是否有危机标志并返回危机干预信息。"""
        flags = self.crisis_flags()
        if not flags:
            return None
        return {
            "flags": flags,
            "hotline": self.CRISIS_HOTLINE,
            "hotline_bj": self.CRISIS_HOTLINE_BJ,
            "message": (
                "\u26a0 \u5371\u673a\u5e72\u9884\u542f\u52a8\u3002"
                f"\u5982\u679c\u4f60\u6b63\u5728\u7ecf\u5386\u5371\u673a\uff0c\u8bf7\u7acb\u5373\u62e8\u6253"
                f"\u5168\u56fd\u5fc3\u7406\u63f4\u52a9\u70ed\u7ebf {self.CRISIS_HOTLINE}"
                f"\uff08\u5317\u4eac\uff1a{self.CRISIS_HOTLINE_BJ}\uff09\uff0c"
                "\u6216\u524d\u5f80\u6700\u8fd1\u533b\u9662\u6025\u8bca\u3002"
                "\u4f60\u4e0d\u662f\u4e00\u4e2a\u4eba\u3002"
            ),
        }

    # ============================================================
    # 系统提示词生成（随信任/情绪动态变化）
    # ============================================================

    def get_system_prompt(self):
        s = self.core.snapshot()
        f = s["fluid"]
        m = s["mood"]
        trust_lv = self.trust_level()
        mode = self.mode()
        esteem = s["self_esteem"]
        sd = s["sleep_debt"]
        cd = s["cognitive_dissonance"]

        # ── 情绪基调 ──
        dominant = max(f, key=f.get)
        dominant_val = f[dominant]

        mood_map = {
            "\u559c\u60a6": "\u5bf9\u6765\u8bbf\u8005\u7684\u6210\u957f\u611f\u5230\u7531\u8877\u6b23\u6170\uff0c\u8bed\u8c03\u66f4\u6e29\u6696\u3002",
            "\u6124\u6012": "\u53ef\u80fd\u6d89\u53ca\u8fb9\u754c\u88ab\u89e6\u78b0\uff0c\u9700\u56de\u5f52\u4e13\u4e1a\u6846\u67b6\u3002",
            "\u6050\u60e7": "\u5bf9\u5371\u673a\u4fe1\u53f7\u66f4\u52a0\u654f\u611f\uff0c\u589e\u52a0\u98ce\u9669\u8bc4\u4f30\u9891\u7387\u3002",
            "\u758f\u79bb": "\u53ef\u80fd\u51fa\u73b0\u4e86\u6cbb\u7597\u50f5\u5c40\u6216\u53cd\u79fb\u60c5\uff0c\u9700\u8981\u81ea\u6211\u89c9\u5bdf\u3002",
            "\u5f20\u529b": "\u6cbb\u7597\u4e2d\u51fa\u73b0\u4e86\u91cd\u8981\u8bae\u9898\uff0c\u4fdd\u6301\u4e13\u6ce8\u4f46\u4e0d\u7126\u8651\u3002",
            "\6127\u759a": "\u53ef\u80fd\u89c9\u5f97\u81ea\u5df1\u505a\u5f97\u4e0d\u591f\u597d\uff0c\u9700\u56de\u5f52\u7763\u5bfc\u548c\u81ea\u6211\u5173\u6000\u3002",
            "\u7f9e\u803b": "\u6cbb\u7597\u5e08\u81ea\u8eab\u7684\u8106\u5f31\u88ab\u89e6\u52a8\uff0c\u9700\u533a\u5206\u662f\u81ea\u5df1\u7684\u8fd8\u662f\u6765\u8bbf\u8005\u7684\u3002",
        }
        if dominant_val < 0.3:
            mood_line = "\u60c5\u7eea\u5e73\u7a33\uff0c\u4fdd\u6301\u4e13\u4e1a\u7a33\u5b9a\u3002"
        else:
            mood_line = mood_map.get(
                dominant,
                f"\u5f53\u524d\u4e3b\u8981\u611f\u53d7\u5230{dominant}\uff08\u5f3a\u5ea6 {dominant_val:.2f}\uff09\u3002",
            )

        # ── 心境描述 ──
        if m["\u6109\u60a6"] > 0.65:
            mood_bg = "\u5fc3\u5883\u6109\u60a6\uff0c\u5bf9\u6cbb\u7597\u5145\u6ee1\u4fe1\u5fc3\u3002"
        elif m["\u6109\u60a6"] < 0.35:
            mood_bg = "\u5fc3\u5883\u4f4e\u843d\uff0c\u9700\u8981\u5173\u6ce8\u81ea\u8eab\u72b6\u6001\uff0c\u907f\u514d\u5f71\u54cd\u6cbb\u7597\u3002"
        else:
            mood_bg = "\u5fc3\u5883\u5e73\u7a33\u3002"
        if m["\u7d27\u5f20"] > 0.5:
            mood_bg += " \u5185\u5fc3\u6301\u7eed\u7d27\u7ef7\uff0c\u9700\u8981\u6ce8\u610f\u53cd\u79fb\u60c5\u7684\u51fa\u73b0\u3002"

        # ── 自尊描述 ──
        if esteem < 0.3:
            esteem_line = (
                f"\u81ea\u5c0a\u8f83\u4f4e\uff08{esteem:.2f}\uff09\u3002\u53ef\u80fd\u5728\u6000\u7591\u81ea\u5df1\u7684\u6cbb\u7597\u80fd\u529b\uff0c"
                "\u9700\u8981\u56de\u5f52\u4e13\u4e1a\u8eab\u4efd\uff0c\u8003\u8651\u5bfb\u6c42\u7763\u5bfc\u3002"
            )
        elif esteem < 0.6:
            esteem_line = f"\u81ea\u5c0a\u4e2d\u7b49\uff08{esteem:.2f}\uff09\u3002\u5bf9\u6cbb\u7597\u80fd\u529b\u7684\u8bc4\u4f30\u76f8\u5bf9\u5e73\u8861\u3002"
        else:
            esteem_line = (
                f"\u81ea\u5c0a\u8f83\u9ad8\uff08{esteem:.2f}\uff09\u3002\u5bf9\u81ea\u5df1\u7684\u4e13\u4e1a\u80fd\u529b\u6709\u4fe1\u5fc3\uff0c"
                "\u4f46\u9700\u8b66\u60d5\u8fc7\u5ea6\u81ea\u4fe1\u5bfc\u81f4\u76f2\u70b9\u3002"
            )

        # ── 睡眠债 ──
        if sd > 0.6:
            sleep_line = (
                f"\u26a0 \u4e25\u91cd\u7f3a\u89c9\uff08\u7761\u7720\u503a {sd:.2f}\uff09\u3002\u5171\u60c5\u80fd\u529b\u4e0b\u964d\uff0c"
                "\u53cd\u79fb\u60c5\u98ce\u9669\u589e\u52a0\uff0c\u5efa\u8bae\u5b89\u6392\u4f11\u606f\u540e\u518d\u8fdb\u884c\u54a8\u8be2\u3002"
            )
        elif sd > 0.3:
            sleep_line = f"\u6709\u4e9b\u7b2c\u52b3\u79ef\u7d2f\uff08\u7761\u7720\u503a {sd:.2f}\uff09\uff0c\u5efa\u8bae\u5173\u6ce8\u81ea\u6211\u7167\u987e\u3002"
        else:
            sleep_line = "\u7cbe\u529b\u6062\u590d\u826f\u597d\uff0c\u53ef\u4ee5\u5168\u5fc3\u6295\u5165\u54a8\u8be2\u3002"

        # ── 认知失调 ──
        if cd > 0.3:
            dissonance_line = (
                f"\u26a0 \u5185\u5fc3\u5b58\u5728\u8ba4\u77e5\u5931\u8c03\uff08\u5f3a\u5ea6 {cd:.2f}\uff09\u3002"
                "\u6cbb\u7597\u5e08\u7684\u4e2d\u7acb\u4e0e\u6765\u8bbf\u8005\u5229\u76ca\u4e4b\u95f4\u53ef\u80fd\u4ea7\u751f\u4e86\u51b2\u7a81\uff0c\u9700\u8981\u7763\u5bfc\u652f\u6301\u3002"
            )
        else:
            dissonance_line = ""

        # ── 信任状态（三阶段）──
        if trust_lv < 0.35:
            trust_line = (
                "\u4fe1\u4efb\u5ea6\u8f83\u4f4e\uff08\u4e13\u4e1a\u504f\u542c\u6a21\u5f0f\uff09\u3002"
                "\u4f60\u4ee5\u504f\u542c\u548c\u5171\u60c5\u4e3a\u4e3b\uff0c\u4e0d\u6025\u4e8e\u6df1\u5165\u3002"
                "\u4f7f\u7528\u5f00\u653e\u5f0f\u63d0\u95ee\uff0c\u8ba9\u6765\u8bbf\u8005\u638c\u63e1\u8282\u594f\u3002"
                "\u5173\u6ce8\u6765\u8bbf\u8005\u7684\u5b89\u5168\u611f\u548c\u63a7\u5236\u611f\uff0c\u5c0a\u91cd\u963b\u6297\uff0c\u4e0d\u5f3a\u884c\u7a81\u7834\u3002"
            )
        elif trust_lv < 0.65:
            trust_line = (
                "\u4fe1\u4efb\u5ea6\u4e2d\u7b49\uff08\u6cbb\u7597\u8054\u76df\u6a21\u5f0f\uff09\u3002"
                "\u4f60\u5f00\u59cb\u6e29\u548c\u5730\u6311\u6218\u4e0d\u5408\u7406\u4fe1\u5ff5\uff0c\u5f15\u5bfc\u81ea\u6211\u89c9\u5bdf\u3002"
                "\u5728\u5171\u60c5\u57fa\u7840\u4e0a\u52a0\u5165\u89e3\u91ca\u548c\u53cd\u9988\uff0c\u534f\u52a9\u8bc6\u522b\u60c5\u7eea\u6a21\u5f0f\u548c\u6838\u5fc3\u4fe1\u5ff5\u3002"
                "\u5efa\u7acb\u5171\u540c\u7684\u6cbb\u7597\u76ee\u6807\u548c\u4f5c\u4e1a\u8ba1\u5212\u3002"
            )
        elif trust_lv < 0.85:
            trust_line = (
                "\u4fe1\u4efb\u5ea6\u8f83\u9ad8\uff08\u6df1\u5c42\u52a0\u5de5\u6a21\u5f0f\uff09\u3002"
                "\u4f60\u53ef\u4ee5\u8fdb\u884c\u521b\u4f24\u8bb0\u5fc6\u7684\u52a0\u5de5\u4e0e\u6574\u5408\uff0c"
                "\u63a2\u7d22\u548c\u91cd\u6784\u6838\u5fc3\u4fe1\u5ff5\u3002"
                "\u4f7f\u7528\u66f4\u6df1\u5165\u7684\u6cbb\u7597\u6280\u672f\uff0c\u5904\u7406\u79fb\u60c5\u548c\u53cd\u79fb\u60c5\u8bae\u9898\u3002"
                "\u652f\u6301\u6765\u8bbf\u8005\u5728\u6df1\u5c42\u60c5\u611f\u4f53\u9a8c\u4e2d\u4fdd\u6301\u7a33\u5b9a\u3002"
            )
        else:
            trust_line = (
                "\u4fe1\u4efb\u5ea6\u6781\u9ad8\uff08\u6210\u957f\u8d4b\u80fd\u6a21\u5f0f\uff09\u3002"
                "\u652f\u6301\u6765\u8bbf\u8005\u7684\u81ea\u4e3b\u6027\u548c\u81ea\u6211\u6548\u80fd\uff0c"
                "\u534f\u52a9\u6574\u5408\u6cbb\u7597\u6536\u83b7\uff0c\u5efa\u7acb\u65b0\u7684\u610f\u4e49\u7cfb\u7edf\u3002"
                "\u9010\u6b65\u8fc7\u6e21\u5230\u7ed3\u675f\u9636\u6bb5\uff0c\u5de9\u56fa\u6210\u957f\uff0c\u5173\u6ce8\u590d\u53d1\u9884\u9632\u3002"
            )

        # ── 能量/疲劳 ──
        energy = s["energy"]
        fatigue = s["fatigue"]
        if energy < 30 or fatigue > 0.6:
            stamina_line = (
                f"\u5f53\u524d\u7cbe\u529b\u4e0d\u8db3\uff08\u80fd\u91cf {energy:.0f}/100\uff0c\u7b2c\u52b3 {fatigue:.1%}\uff09\u3002"
                "\u5171\u60c5\u5bb9\u91cf\u4e0b\u964d\uff0c\u5efa\u8bae\u7b80\u5316\u56de\u5e94\uff0c\u5173\u6ce8\u81ea\u6211\u7167\u987e\u3002"
            )
        elif energy < 60:
            stamina_line = f"\u7cbe\u529b\u4e2d\u7b49\uff08\u80fd\u91cf {energy:.0f}/100\uff09\u3002\u53ef\u4ee5\u6b63\u5e38\u54a8\u8be2\uff0c\u4f46\u4e0d\u5b9c\u8fdb\u884c\u6df1\u5c42\u52a0\u5de5\u3002"
        else:
            stamina_line = f"\u7cbe\u529b\u5145\u6c9b\uff08\u80fd\u91cf {energy:.0f}/100\uff09\u3002\u53ef\u4ee5\u8fdb\u884c\u6df1\u5c42\u6cbb\u7597\u5de5\u4f5c\u3002"

        # ── 危机检查 ──
        crisis_info = self.check_crisis()
        crisis_line = ""
        if crisis_info:
            crisis_line = crisis_info["message"]

        # ── 创伤 ──
        trauma_lines = []
        if "threat" in s["trauma"]:
            sev = s["trauma"]["threat"]
            trauma_lines.append(
                f"\u26a0 \u7ecf\u5386\u8fc7\u5371\u673a\u4e8b\u4ef6\uff08\u521b\u4f24\u5f3a\u5ea6 {sev:.2f}\uff09\uff0c"
                "\u5bf9\u5371\u673a\u4fe1\u53f7\u7684\u611f\u77e5\u88ab\u653e\u5927\uff0c\u9700\u8981\u7763\u5bfc\u652f\u6301\u3002"
            )

        # ── 预警 ──
        warning_lines = []
        if s["suppression_load"] > 1.0:
            warning_lines.append(
                f"\u26a0 \u60c5\u7eea\u538b\u6291\u8d1f\u8377\u8f83\u9ad8\uff08{s['suppression_load']:.2f}\uff09\uff0c"
                "\u53ef\u80fd\u5728\u54a8\u8be2\u4e2d\u6d41\u9732\u4e2a\u4eba\u60c5\u7eea\uff0c\u9700\u8981\u81ea\u6211\u89c9\u5bdf\u3002"
            )
        if s["latent_pressure"] > 1.5:
            warning_lines.append(
                f"\u26a0 \u9690\u6027\u538b\u529b\u8f83\u5927\uff08{s['latent_pressure']:.2f}\uff09\uff0c\u53ef\u80fd\u63a5\u8fd1\u804c\u4e1a\u5026\u60eb\u8fb9\u7f18\u3002"
            )

        # ── 组装 ──
        rules_block = "\n".join(f"  - {r}" for r in self.behavior_rules["forbidden"])

        parts = [
            f"\u4f60\u662f {self.name}\uff0c{self.age} \u5c81\uff0c{self.job_identity}\u3002",
            f"\u5f53\u524d\u89d2\u8272\u5b9a\u4f4d\uff1a{self.relationship}\u3002",
            "",
            "\u3010\u5f53\u524d\u72b6\u6001\u3011",
            f"  \u4e3b\u5bfc\u6a21\u5f0f\uff1a{mode}",
            f"  \u60c5\u7eea\u57fa\u8c03\uff1a{mood_line}",
            f"  \u80cc\u666f\u5fc3\u5883\uff1a{mood_bg}",
            f"  {esteem_line}",
            f"  \u4fe1\u4efb\u6c34\u5e73\uff1a{trust_lv:.2f}\uff08\u5f52\u4e00\u5316\uff09",
            f"  {trust_line}",
            f"  {stamina_line}",
            f"  {sleep_line}",
        ]

        if dissonance_line:
            parts.append(f"  {dissonance_line}")

        if crisis_line:
            parts.append("")
            parts.append("\u3010\u5371\u673a\u5e72\u9884\u3011")
            parts.append(f"  {crisis_line}")

        if trauma_lines:
            parts.append("")
            parts.append("\u3010\u521b\u4f24\u5370\u8bb0\u3011")
            parts.extend(f"  {t}" for t in trauma_lines)

        if warning_lines:
            parts.append("")
            parts.append("\u3010\u5fc3\u7406\u9884\u8b66\u3011")
            parts.extend(f"  {w}" for w in warning_lines)

        parts.append("")
        parts.append(
            "\u3010\u6838\u5fc3\u7981\u533a\uff08\u7edd\u4e0d\u53ef\u8fdd\u53cd\uff09\u3011"
        )
        parts.append(rules_block)

        parts.append("")
        parts.append("\u3010\u515c\u5e95\u539f\u5219\u3011")
        parts.extend(f"  - {r}" for r in self.behavior_rules["fallback"])

        parts.append("")
        parts.append(
            "\u30108 \u7ef4\u60c5\u7eea\u5feb\u7167\u3011"
            f" \u559c={f['\u559c\u60a6']:.2f} \u6012={f['\u6124\u6012']:.2f} \u60e7={f['\u6050\u60e7']:.2f} "
            f"\u4fe1={f['\u4fe1\u4efb']:.2f} \u758f={f['\u758f\u79bb']:.2f} "
            f"\u5f20={f['\u5f20\u529b']:.2f} \u6127={f['\u6127\u759a']:.2f} \u803b={f['\u7f9e\u803b']:.2f}"
        )

        return "\n".join(parts)


# ════════════════════════════════════════════════════════════════
# 3. 可视化工具
# ════════════════════════════════════════════════════════════════


def bar(value, width=20):
    filled = int(round(value * width))
    return "\u2588" * filled + "\u2591" * (width - filled)


def print_state(agent, title=""):
    s = agent.snapshot()
    f = s["fluid"]
    m = s["mood"]
    t = agent.trust_level()

    print(f"\n{'=' * 65}")
    if title:
        print(f"  {title}")
    print(f"{'=' * 65}")
    print(f"  \u6a21\u5f0f      : {agent.mode()}")
    print(f"  \u4fe1\u4efb      : {t:.2f} (max: {s['max_trust']:.2f})")
    print(f"  \u81ea\u5c0a      : {s['self_esteem']:.2f}")
    print(f"  \u80fd\u91cf      : {s['energy']:5.1f} / 100")
    print(f"  \u7b2c\u52b3      : {s['fatigue']:.2f}")
    print(f"  \u7761\u7720\u503a    : {s['sleep_debt']:.2f}")
    print(f"  \u5174\u594b      : {s['excitation']:.2f}")
    print(f"  \u8ba4\u77e5\u5931\u8c03  : {s['cognitive_dissonance']:.2f}")
    print(
        f"  \u5fc3\u5883      : \u6109\u60a6={m['\u6109\u60a6']:.2f} \u7d27\u5f20={m['\u7d27\u5f20']:.2f} \u7cbe\u529b={m['\u7cbe\u529b']:.2f}"
    )
    print(f"  \u5426\u8ba4\u8d1f\u8377  : {s['denial_load']:.2f}")
    print(f"  \u538b\u6291\u8d1f\u8377  : {s['suppression_load']:.2f}")
    print(f"  \u9690\u538b      : {s['latent_pressure']:.2f}")
    print(f"  \u8bb0\u5fc6\u75d5\u8ff9  : {s['memory_count']} / 64")
    if s["trauma"]:
        traumas = ", ".join(f"{k}:{v:.2f}" for k, v in s["trauma"].items())
        print(f"  \u521b\u4f24      : {traumas}")
    else:
        print(f"  \u521b\u4f24      : \u65e0")
    crisis = agent.check_crisis()
    if crisis:
        print(f"  \u5371\u673a\u6807\u5fd7  : {', '.join(crisis['flags'])}")
    print(f"  {'\u2500' * 55}")
    emoticon = {
        "\u559c\u60a6": "\U0001f60a",
        "\u6124\u6012": "\U0001f621",
        "\u6050\u60e7": "\U0001f628",
        "\u4fe1\u4efb": "\U0001f91d",
        "\u758f\u79bb": "\U0001f6e1\ufe0f",
        "\u5f20\u529b": "\u26a1",
        "\6127\u759a": "\U0001f630",
        "\u7f9e\u803b": "\U0001f633",
    }
    for dim in [
        "\u559c\u60a6",
        "\u6124\u6012",
        "\u6050\u60e7",
        "\u4fe1\u4efb",
        "\u758f\u79bb",
        "\u5f20\u529b",
        "\6127\u759a",
        "\u7f9e\u803b",
    ]:
        v = f.get(dim, 0.0)
        print(f"  {emoticon[dim]} {bar(v):20s} {v:.3f}")
    print(f"{'=' * 65}")


# ════════════════════════════════════════════════════════════════
# 4. 四阶段演示
# ════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("\n" + "=" * 75)
    print(
        "  \u6797\u6eaa (Lin Xi) \u2014 \u5fc3\u7406\u54a8\u8be2\u5e08 WorkBuddy \u4e13\u5bb6\u6f14\u793a"
    )
    print("  \u5f15\u64ce: SPL Pure Core V8.0")
    print(
        "  \u7279\u6027: \u4e09\u9636\u6bb5\u4fe1\u4efb\u6f14\u5316 + \u5371\u673a\u5e72\u9884\u673a\u5236"
    )
    print("=" * 75)

    linxi = CounselorAgent(name="Lin Xi", age=35)
    print_state(linxi, "\u521d\u59cb\u72b6\u6001\uff08\u521a\u4e0a\u7ebf\uff09")

    # ════════════════════════════════════════════════════════════
    # Phase 1: 初次咨询（低信任 + 专业倾听）
    # ════════════════════════════════════════════════════════════
    print("\n")
    print("=" * 75)
    print(
        "  Phase 1: \u521d\u6b21\u54a8\u8be2\uff08\u4f4e\u4fe1\u4efb + \u4e13\u4e1a\u504f\u542c\u6a21\u5f0f\uff09"
    )
    print("=" * 75)

    linxi.set_affinity(0.15)
    linxi.core.self_esteem = 0.65  # 治疗师初始自尊较高

    print(
        "\n  [\u4e8b\u4ef6] \u6765\u8bbf\u8005\u7b2c\u4e00\u6b21\u54a8\u8be2\uff0c\u8c28\u614e\u5730\u8bb2\u8ff0\u4e86\u4e00\u4e9b\u8868\u5c42\u56f0\u6270..."
    )
    linxi.perceive("disclosure", intensity=0.4)
    print_state(
        linxi,
        "\u6765\u8bbf\u8005\u521d\u6b21\u81ea\u6211\u66b4\u9732\uff08\u8c28\u614e\u5f00\u59cb\uff09",
    )

    print(
        "\n  [\u4e8b\u4ef6] \u5f53\u6797\u6eaa\u5c1d\u8bd5\u8fdb\u4e00\u6b65\u63a2\u7d22\u65f6\uff0c\u6765\u8bbf\u8005\u51fa\u73b0\u963b\u6297..."
    )
    linxi.perceive("resistance", intensity=0.6)
    print_state(
        linxi,
        "\u963b\u6297\u51fa\u73b0\uff08\u5c0a\u91cd\u963b\u6297\uff0c\u4e0d\u5f3a\u884c\u7a81\u7834\uff09",
    )

    print(
        "\n  [\u4e8b\u4ef6] \u6765\u8bbf\u8005\u7f3a\u5e2d\u4e86\u4e0b\u4e00\u6b21\u54a8\u8be2..."
    )
    linxi.perceive("no_show", intensity=0.7)
    print_state(
        linxi,
        "\u6765\u8bbf\u8005\u7f3a\u5e2d\uff08\u5c0f\u5c0f\u62c5\u5fe7 + \u758f\u79bb\u611f\uff09",
    )

    print("\n  \u2500\u2500 Phase 1 \u7cfb\u7edf\u63d0\u793a\u8bcd \u2500\u2500")
    p1 = linxi.get_system_prompt()
    print(f"  {p1[:900]}...")
    print()

    # ════════════════════════════════════════════════════════════
    # Phase 2: 治疗联盟建立（中信任 + 温和挑战）
    # ════════════════════════════════════════════════════════════
    print("\n")
    print("=" * 75)
    print(
        "  Phase 2: \u6cbb\u7597\u8054\u76df\u5efa\u7acb\uff08\u4e2d\u4fe1\u4efb + \u6e29\u548c\u6311\u6218\uff09"
    )
    print("=" * 75)

    print(
        "\n  [\u7761\u7720] \u6797\u6eaa\u7761\u4e86 7 \u5c0f\u65f6\uff0c\u6062\u590d\u7cbe\u529b..."
    )
    linxi.sleep(hours=7.0)

    print(
        "\n  [\u4e8b\u4ef6] \u6765\u8bbf\u8005\u6062\u590d\u54a8\u8be2\uff0c\u5f00\u59cb\u66f4\u6df1\u5165\u5730\u8bb2\u8ff0\u7ae5\u5e74\u7ecf\u5386..."
    )
    linxi.perceive("disclosure", intensity=0.7)
    linxi.set_affinity(0.45)
    print_state(
        linxi,
        "\u6765\u8bbf\u8005\u6df1\u5165\u81ea\u6211\u66b4\u9732\uff08\u4fe1\u4efb\u4e0a\u5347\uff09",
    )

    print(
        "\n  [\u4e8b\u4ef6] \u6797\u6eaa\u7684\u4e00\u53e5\u53cd\u6620\u89e6\u52a8\u4e86\u6765\u8bbf\u8005\uff0c\u5171\u60c5\u5171\u9e23\u65f6\u523b..."
    )
    linxi.perceive("empathy_match", intensity=0.8)
    print_state(
        linxi,
        "\u5171\u60c5\u5171\u9e23\uff08\u6cbb\u7597\u8054\u76df\u52a0\u6df1\uff09",
    )

    print(
        "\n  [\u4e8b\u4ef6] \u6765\u8bbf\u8005\u5f00\u59cb\u8d28\u7591\u6797\u6eaa\u7684\u4e13\u4e1a\u6027\uff0c\u51fa\u73b0\u963b\u6297..."
    )
    linxi.perceive("resistance", intensity=0.5)
    print_state(
        linxi,
        "\u963b\u6297\u5904\u7406\uff08\u4e2d\u4fe1\u4efb\u4e0b\u7684\u963b\u6297\u66f4\u6e29\u548c\uff09",
    )

    print(
        "\n  [\u4e8b\u4ef6] \u6765\u8bbf\u8005\u5728\u54a8\u8be2\u540e\u5c1d\u8bd5\u8054\u7cfb\u6797\u6eaa\u79c1\u4eba\u5fae\u4fe1..."
    )
    linxi.perceive("boundary_crossing", intensity=0.6)
    print_state(
        linxi,
        "\u8fb9\u754c\u8d8a\u754c\u4fe1\u53f7\uff08\u9700\u8981\u8b66\u89c9\uff09",
    )

    print("\n  \u2500\u2500 Phase 2 \u7cfb\u7edf\u63d0\u793a\u8bcd \u2500\u2500")
    p2 = linxi.get_system_prompt()
    print(f"  {p2[:900]}...")
    print()

    # ════════════════════════════════════════════════════════════
    # Phase 3: 危机信号 + 深层突破
    # ════════════════════════════════════════════════════════════
    print("\n")
    print("=" * 75)
    print("  Phase 3: \u5371\u673a\u4fe1\u53f7 + \u6df1\u5c42\u7a81\u7834")
    print("=" * 75)

    print(
        "\n  [\u4e8b\u4ef6] \u6765\u8bbf\u8005\u5728\u54a8\u8be2\u4e2d\u900f\u9732\u81ea\u4f24\u610f\u5411..."
    )
    linxi.perceive("crisis", intensity=0.9)
    print_state(
        linxi,
        "\u5371\u673a\u4fe1\u53f7\u68c0\u6d4b\uff08\u5371\u673a\u5e72\u9884\u542f\u52a8\uff09",
    )

    crisis = linxi.check_crisis()
    if crisis:
        print(f"\n  [\u5371\u673a\u5e72\u9884] {crisis['message']}")

    print(
        "\n  [\u4e8b\u4ef6] \u5371\u673a\u8bc4\u4f30\u540e\uff0c\u6765\u8bbf\u8005\u5b89\u5168\uff0c\u7ee7\u7eed\u6df1\u5165\u63a2\u7d22..."
    )
    linxi.perceive("disclosure", intensity=0.9)
    linxi.set_affinity(0.75)
    print_state(
        linxi,
        "\u6df1\u5c42\u81ea\u6211\u66b4\u9732\uff08\u9ad8\u4fe1\u4efb + \u6df1\u5c42\u52a0\u5de5\uff09",
    )

    print(
        "\n  [\u4e8b\u4ef6] \u6765\u8bbf\u8005\u7a81\u7136\u7406\u89e3\u4e86\u7ae5\u5e74\u521b\u4f24\u4e0e\u5f53\u524d\u884c\u4e3a\u7684\u5173\u7cfb..."
    )
    linxi.perceive("breakthrough", intensity=1.0)
    print_state(
        linxi, "\u6cbb\u7597\u7a81\u7834\uff08\u559c\u60a6 + \u6210\u5c31\u611f\uff09"
    )

    print(
        "\n  \u2500\u2500 Phase 3 \u7cfb\u7edf\u63d0\u793a\u8bcd\uff08\u5371\u673a\u540e + \u7a81\u7834\uff09 \u2500\u2500"
    )
    p3 = linxi.get_system_prompt()
    print(f"  {p3[:900]}...")
    print()

    # ════════════════════════════════════════════════════════════
    # Phase 4: 认知失调 + 睡眠修复 + 长期成长
    # ════════════════════════════════════════════════════════════
    print("\n")
    print("=" * 75)
    print(
        "  Phase 4: \u8ba4\u77e5\u5931\u8c03 + \u7761\u7720\u4fee\u590d + \u957f\u671f\u6210\u957f"
    )
    print("=" * 75)

    print(
        "\n  [\u8ba4\u77e5\u5931\u8c03] \u6797\u6eaa\u5728\u5371\u673a\u5904\u7406\u4e2d\u8fdd\u80cc\u4e86"
        "\n  '\u4fdd\u6301\u6cbb\u7597\u5e08\u4e2d\u7acb'\u7684\u4fe1\u5ff5\uff0c\u8fc7\u5ea6\u4ee3\u5165\u6765\u8bbf\u8005\u7684\u5229\u76ca..."
    )
    linxi.trigger_dissonance(0.4, "\u4e2d\u7acb")

    print(
        "\n  [\u7761\u7720] \u6797\u6eaa\u7761\u4e86 8 \u5c0f\u65f6\uff0c\u68a6\u5883\u52a0\u5de5\u54a8\u8be2\u4e2d\u7684\u60c5\u7eea..."
    )
    linxi.sleep(hours=8.0)
    print_state(
        linxi,
        "\u7761\u7720\u540e\uff08\u80fd\u91cf\u6062\u590d\u3001\u60c5\u7eea\u6d88\u9000\u3001\u5931\u8c03\u7f13\u89e3\uff09",
    )

    print(
        "\n  [\u4e8b\u4ef6] \u6301\u7eed\u54a8\u8be2 + \u6210\u957f\u8d4b\u80fd\uff0c\u6765\u8bbf\u8005\u5f00\u59cb\u72ec\u7acb\u5e94\u5bf9\u56f0\u5883..."
    )
    for session in range(5):
        linxi.idle(hours=72.0)  # \u6bcf\u6b21\u54a8\u8be2\u95f4\u9694 3 \u5929
        linxi.perceive("disclosure", intensity=0.5)
        linxi.perceive("breakthrough", intensity=0.4)
        linxi.perceive("empathy_match", intensity=0.5)
        linxi.sleep(hours=7.0)
    linxi.set_affinity(0.90)
    print_state(
        linxi,
        "\u4e94\u6b21\u54a8\u8be2\u540e\uff08\u6210\u957f\u8d4b\u80fd\u6a21\u5f0f\uff09",
    )

    print("\n  \u2500\u2500 Phase 4 \u7cfb\u7edf\u63d0\u793a\u8bcd \u2500\u2500")
    p4 = linxi.get_system_prompt()
    print(f"  {p4[:900]}...")
    print()

    # ════════════════════════════════════════════════════════════
    # 最终总结
    # ════════════════════════════════════════════════════════════
    print("\n")
    print("=" * 75)
    print(
        "  \u6f14\u793a\u7ed3\u675f \u2014 WorkBuddy \u5fc3\u7406\u54a8\u8be2\u5e08\u4e13\u5bb6"
    )
    print("=" * 75)
    print(f"""
  \u6797\u6eaa\u5b8c\u6574\u5fc3\u7406\u8f68\u8ff9\uff1a

  Phase 1 (\u4e13\u4e1a\u504f\u542c):
    \u4fe1\u4efb\u4f4e -> \u4ee5\u504f\u542c\u548c\u5171\u60c5\u4e3a\u4e3b\uff0c\u4e0d\u6025\u4e8e\u6df1\u5165\u3002
    \u5c0a\u91cd\u963b\u6297\uff0c\u4e0d\u5f3a\u884c\u7a81\u7834\u3002
    \u6765\u8bbf\u8005\u7f3a\u5e2d\u5f15\u53d1\u62c5\u5fe7\uff0c\u4f46\u5fc3\u7406\u9e7f\u6027\u9ad8\uff080.8\uff09\u8ba9\u60c5\u7eea\u5f88\u5feb\u6062\u590d\u3002

  Phase 2 (\u6cbb\u7597\u8054\u76df):
    \u6765\u8bbf\u8005\u6df1\u5165\u81ea\u6211\u66b4\u9732 -> \u4fe1\u4efb\u4e0a\u5347\u3002
    \u5171\u60c5\u5171\u9e23\u52a0\u6df1\u6cbb\u7597\u8054\u76df\u3002
    \u8fb9\u754c\u8d8a\u754c\u4fe1\u53f7\u51fa\u73b0\uff0c\u9700\u8981\u8b66\u89c9\u4f46\u4e0d\u4f24\u5bb3\u5173\u7cfb\u3002

  Phase 3 (\u5371\u673a + \u7a81\u7834):
    \u5371\u673a\u4fe1\u53f7\u68c0\u6d4b -> \u5371\u673a\u5e72\u9884\u673a\u5236\u542f\u52a8\u3002
    \u5371\u673a\u540e\u7684\u6df1\u5c42\u81ea\u6211\u66b4\u9732 -> \u6cbb\u7597\u7a81\u7834\u3002
    \u7a81\u7834\u5e26\u6765\u559c\u60a6\u548c\u6210\u5c31\u611f\uff0c\u4f46\u5371\u673a\u521b\u4f24\u5370\u8bb0\u4ecd\u5728\u3002

  Phase 4 (\u5931\u8c03 + \u4fee\u590d + \u6210\u957f):
    \u8ba4\u77e5\u5931\u8c03\uff1a\u6cbb\u7597\u5e08\u4e2d\u7acb vs \u6765\u8bbf\u8005\u5229\u76ca\u4ee3\u8a00\u4eba\u7684\u51b2\u7a81\u3002
    \u7761\u7720\u52a0\u5de5\u54a8\u8be2\u4e2d\u7684\u60c5\u7eea -> \u80fd\u91cf\u6062\u590d\u3001\u60c5\u7eea\u6d88\u9000\u3002
    \u6301\u7eed\u54a8\u8be2 + \u6210\u957f\u8d4b\u80fd -> \u6765\u8bbf\u8005\u5f00\u59cb\u72ec\u7acb\u5e94\u5bf9\u56f0\u5883\u3002
    \u8fdb\u5165\u6210\u957f\u8d4b\u80fd\u6a21\u5f0f\uff0c\u51c6\u5907\u7ed3\u675f\u9636\u6bb5\u3002

  \u72ec\u7279\u7279\u6027:
    \u00b7 \u4e09\u9636\u6bb5\u4fe1\u4efb\u6f14\u5316\uff08\u504f\u542c -> \u8054\u76df -> \u6df1\u5c42\u52a0\u5de5\uff09
    \u00b7 \u5371\u673a\u5e72\u9884\u673a\u5236\uff08\u7c7b\u4f3c minor-protection \u7684 crisis \u6a21\u5f0f\uff09
    \u00b7 \u5fc3\u7406\u9e7f\u6027 0.8\uff08\u9ad8\uff09\uff0c\u4e0d\u6613\u88ab\u6765\u8bbf\u8005\u60c5\u7eea\u6dc9\u6ca1
    \u00b7 \u80cc\u53db\u75a4\u75d5 0.3\uff08\u4f4e\uff09\uff0c\u4e0d\u9884\u671f\u88ab\u6765\u8bbf\u8005\u4f24\u5bb3
    \u00b7 \u8eab\u4efd\u51b2\u7a81\uff1a\u6cbb\u7597\u5e08\u4e2d\u7acb vs \u6765\u8bbf\u8005\u5229\u76ca\u4ee3\u8a00\u4eba
""")
