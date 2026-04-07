"""Main agent loop: perceive → decide → execute."""

from __future__ import annotations

import time

from .ai.base import AIBackend, Action
from .executor import applescript, keyboard, mouse
from .perception import accessibility, screenshot
from .safety.confirm import confirm_action, is_dangerous


class Agent:
    """The main automation agent that orchestrates perception, AI, and execution."""

    def __init__(
        self,
        backend: AIBackend,
        max_steps: int = 20,
        use_screenshot: bool = True,
        verbose: bool = False,
    ):
        self.backend = backend
        self.max_steps = max_steps
        self.use_screenshot = use_screenshot
        self.verbose = verbose
        self.history: list[Action] = []
        self._target_app: str | None = None  # Track which app we're operating on
        self._current_ui_tree: accessibility.UIElement | None = None

    # Common app name mappings (Chinese/English -> macOS app name)
    APP_ALIASES: dict[str, str] = {
        "计算器": "Calculator",
        "calculator": "Calculator",
        "safari": "Safari",
        "finder": "Finder",
        "chrome": "Google Chrome",
        "谷歌浏览器": "Google Chrome",
        "备忘录": "Notes",
        "notes": "Notes",
        "终端": "Terminal",
        "terminal": "Terminal",
        "系统设置": "System Settings",
        "微信": "WeChat",
        "wechat": "WeChat",
        "邮件": "Mail",
        "mail": "Mail",
        "音乐": "Music",
        "music": "Music",
        "日历": "Calendar",
        "calendar": "Calendar",
        "地图": "Maps",
        "maps": "Maps",
        "提醒事项": "Reminders",
        "reminders": "Reminders",
        "照片": "Photos",
        "photos": "Photos",
        "信息": "Messages",
        "messages": "Messages",
        "文本编辑": "TextEdit",
        "textedit": "TextEdit",
        "预览": "Preview",
        "preview": "Preview",
    }

    def _detect_target_app(self, task: str) -> str | None:
        """Detect the target application from the task description."""
        task_lower = task.lower()
        for alias, app_name in self.APP_ALIASES.items():
            if alias in task_lower:
                return app_name
        return None

    def run(self, task: str) -> None:
        """Run the agent to complete a task."""
        print(f"🎯 Task: {task}")
        self.history = []

        # Check accessibility permission
        if not accessibility.check_accessibility_permission():
            print(
                "❌ Accessibility permission not granted.\n"
                "   Go to System Settings > Privacy & Security > Accessibility\n"
                "   and add your terminal app."
            )
            return

        # Auto-detect and open target app from task description
        detected_app = self._detect_target_app(task)
        if detected_app:
            print(f"📱 Detected target app: {detected_app}")
            try:
                applescript.open_application(detected_app)
                self._target_app = detected_app
                self.history.append(
                    Action(type="open_app", text=detected_app, reason="Auto-detected from task")
                )
                import time as _time
                _time.sleep(1)
            except Exception as e:
                print(f"⚠️  Could not open {detected_app}: {e}")

        for step in range(1, self.max_steps + 1):
            print(f"\n--- Step {step}/{self.max_steps} ---")

            # 0. Re-activate target app if we know it (focus may have returned to terminal)
            if self._target_app:
                try:
                    current = applescript.get_frontmost_app()
                    if current != self._target_app:
                        if self.verbose:
                            print(f"🔄 Refocusing {self._target_app} (was {current})")
                        applescript.open_application(self._target_app)
                        time.sleep(0.5)
                except Exception:
                    pass

            # 1. Perceive — UI tree first, screenshot only if UI tree lacks interactive elements
            ui_tree_text = self._perceive_ui()
            need_screenshot = self._needs_screenshot(ui_tree_text)
            screenshot_b64 = self._perceive_screenshot() if need_screenshot else None
            if self.verbose:
                if need_screenshot:
                    print("📸 Using screenshot (UI tree lacks interactive elements)")
                else:
                    print("⚡ Skipping screenshot (UI tree is sufficient)")

            # 2. Decide (with retry on parse error)
            print("🤔 Thinking...")
            action = None
            for attempt in range(2):
                try:
                    action = self.backend.decide(
                        task, ui_tree_text, screenshot_b64, self.history
                    )
                    break
                except Exception as e:
                    if attempt == 0:
                        if self.verbose:
                            print(f"⚠️  AI error (retrying): {e}")
                        continue
                    print(f"❌ AI error: {e}")
            if action is None:
                self.history.append(Action(type="error", reason="AI failed to respond"))
                continue

            print(f"➡️  {action}")

            # 3. Safety check
            if is_dangerous(action):
                if not confirm_action(action):
                    print("⏭️  Skipped by user.")
                    self.history.append(
                        Action(type="skipped", reason="User declined")
                    )
                    continue

            # 4. Execute
            try:
                self._execute(action)
            except Exception as e:
                print(f"❌ Execution error: {e}")
                self.history.append(
                    Action(type="error", reason=str(e))
                )
                continue

            self.history.append(action)

            # 5. Check if done
            if action.type == "done":
                print(f"\n✅ Task completed: {action.reason}")
                return

            # Wait for UI to settle
            time.sleep(0.5)

        print(f"\n⚠️  Reached max steps ({self.max_steps}) without completing.")

    def _needs_screenshot(self, ui_tree_text: str | None) -> bool:
        """Determine if screenshot is needed based on UI tree quality."""
        if not self.use_screenshot:
            return False
        if not ui_tree_text or len(ui_tree_text) < 100:
            return True
        # Check if UI tree has real interactive elements (not just menus/window frames)
        tree = self._current_ui_tree
        if not tree:
            return True
        interactive = []
        self._collect_elements(tree, interactive)
        # Count elements that are clickable and have labels (excluding menu items)
        useful = [
            el for el in interactive
            if el.role in ("AXButton", "AXTextField", "AXTextArea", "AXCheckBox",
                          "AXRadioButton", "AXSlider", "AXPopUpButton")
            and el.label and el.label != el.role
            and el.size != (0, 0)
            and "AXMenuItem" not in el.role
        ]
        # If very few useful interactive elements, we need screenshot
        return len(useful) < 3

    def _perceive_ui(self) -> str | None:
        """Read the UI element tree."""
        try:
            # Use target app name for PID-based lookup (works even when not frontmost)
            self._current_ui_tree = accessibility.get_ui_tree(
                max_depth=8, app_name=self._target_app
            )
            if self._current_ui_tree:
                text = self._current_ui_tree.to_text()
                if self.verbose:
                    print(f"📋 UI tree:\n{text[:500]}...")
                return text
        except Exception as e:
            if self.verbose:
                print(f"⚠️  UI tree error: {e}")
        self._current_ui_tree = None
        return None

    def _perceive_screenshot(self) -> str | None:
        """Capture a screenshot."""
        if not self.use_screenshot:
            return None
        try:
            b64 = screenshot.capture_to_base64(max_width=1280)
            if self.verbose:
                print(f"📸 Screenshot captured ({len(b64)} bytes b64)")
            return b64
        except Exception as e:
            if self.verbose:
                print(f"⚠️  Screenshot error: {e}")
        return None

    def _find_element_by_label(self, label: str) -> accessibility.UIElement | None:
        """Find a UI element by label in the current UI tree.

        Tries exact match first, then case-insensitive, then partial match.
        """
        tree = getattr(self, "_current_ui_tree", None)
        if not tree:
            return None

        # Collect all leaf-ish elements (buttons, text fields, etc.)
        all_elements: list[accessibility.UIElement] = []
        self._collect_elements(tree, all_elements)

        # 1. Exact title match
        for el in all_elements:
            if el.title == label:
                return el

        # 2. Case-insensitive title match
        label_lower = label.lower()
        for el in all_elements:
            if el.title.lower() == label_lower:
                return el

        # 3. Exact description match
        for el in all_elements:
            if el.description == label:
                return el

        # 4. Exact value match
        for el in all_elements:
            if str(el.value) == label:
                return el

        # 5. Partial match in title/description
        for el in all_elements:
            if label_lower in el.title.lower() or label_lower in el.description.lower():
                return el

        return None

    def _collect_elements(
        self, element: accessibility.UIElement, result: list[accessibility.UIElement]
    ) -> None:
        """Recursively collect all elements from the UI tree."""
        # Add elements that are interactive or have labels
        if element.size != (0, 0):
            result.append(element)
        for child in element.children:
            self._collect_elements(child, result)

    def _execute(self, action: Action) -> None:
        """Execute an action."""
        match action.type:
            case "click_element":
                if not action.element:
                    raise ValueError("click_element requires element label")
                # Ensure target app is focused
                if self._target_app:
                    try:
                        applescript.open_application(self._target_app)
                        time.sleep(0.3)
                    except Exception:
                        pass
                # Find element by label in accessibility tree
                el = self._find_element_by_label(action.element)
                if el and el.size != (0, 0):
                    cx, cy = el.center
                    if self.verbose:
                        print(f"   📍 Found element '{action.element}' at center ({cx}, {cy})")
                    mouse.click(cx, cy)
                else:
                    raise ValueError(
                        f"Element '{action.element}' not found in UI tree. "
                        f"Available elements: {self._list_available_labels()}"
                    )

            case "click":
                if action.x is None or action.y is None:
                    raise ValueError("Click action requires x and y coordinates")
                if self._target_app:
                    try:
                        applescript.open_application(self._target_app)
                        time.sleep(0.3)
                    except Exception:
                        pass
                mouse.click(action.x, action.y)

            case "type":
                if not action.text:
                    raise ValueError("Type action requires text")
                keyboard.type_text(action.text)

            case "key":
                if not action.text:
                    raise ValueError("Key action requires key name")
                keyboard.press_key(action.text)

            case "hotkey":
                if not action.text:
                    raise ValueError("Hotkey action requires key combination")
                keys = [k.strip() for k in action.text.split("+")]
                keyboard.hotkey(*keys)

            case "open_app":
                if not action.text:
                    raise ValueError("open_app action requires app name")
                applescript.open_application(action.text)
                self._target_app = action.text
                time.sleep(1)

            case "scroll":
                x = action.x or 0
                y = action.y or 0
                direction = (action.text or "down").lower()
                delta = 3 if direction == "up" else -3
                mouse.scroll(x, y, delta)

            case "wait":
                time.sleep(1)

            case "done":
                pass

            case _:
                raise ValueError(f"Unknown action type: {action.type}")

    def _list_available_labels(self) -> str:
        """List available element labels for error messages."""
        tree = getattr(self, "_current_ui_tree", None)
        if not tree:
            return "(no UI tree)"
        elements: list[accessibility.UIElement] = []
        self._collect_elements(tree, elements)
        labels = [el.label for el in elements if el.label and el.label != el.role]
        return ", ".join(labels[:20])
