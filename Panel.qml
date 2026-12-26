import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Io
import qs.Ui
import qs.Commons
import qs.Commons as Commons

Panel {
  id: root
  moduleName: "blackcode.power-menu"
  ipcTarget: "blackcode.power-menu"
  manageIpc: true

  Commons.Translations {
    id: strings
    directory: Qt.resolvedUrl("i18n")
  }

  // Settings (shell.json → bar layout entry):
  //   "confirm": false|true|[...]   actions that ask for confirmation (true = logout/reboot/shutdown + custom confirm:true)
  //   "armDelayMs": 300             delay before Enter confirms (0-5000 ms)
  //   "probeTimeoutMs": 2000        timeout for each availability helper (300-10000 ms)
  //   "pinned": false               let the button sit anywhere instead of the far right
  //   "showUptime": true            show the uptime line in the header (and refresh while open)
  //   "showShortcutHint": true      show the keyboard shortcut hint at the bottom
  //   "disabledActions": [...]      hide actions by key (lock, logout, suspend, hibernate, reboot, shutdown, or custom keys)
  //   "customActions": [...]        up to 3 extra actions assigned fixed keys 7-9: { key, label, icon, command, confirm }
  readonly property bool pinned: setting("pinned", true) !== false
  readonly property bool showUptime: boolSetting(setting("showUptime", true), true)
  readonly property bool showShortcutHint: boolSetting(setting("showShortcutHint", true), true)
  readonly property var disabledActions: normalizeActionKeys(setting("disabledActions", []))
  readonly property var customActions: parseCustomActions(setting("customActions", []), reservedActionKeys)
  readonly property int confirmArmDelay: {
    const value = setting("armDelayMs", 300)
    if (typeof value !== "number" || !isFinite(value)) return 300
    return Math.max(0, Math.min(5000, Math.round(value)))
  }
  readonly property int probeTimeoutMs: {
    const value = setting("probeTimeoutMs", 2000)
    if (typeof value !== "number" || !isFinite(value)) return 2000
    return Math.max(300, Math.min(10000, Math.round(value)))
  }
  readonly property string probeTimeoutSec: String(root.probeTimeoutMs / 1000)

  function boolSetting(value, fallback) {
    return typeof value === "boolean" ? value : fallback
  }

  // Keys are trimmed, lower-cased, de-duplicated and empty/non-string entries dropped.
  function normalizeActionKeys(value) {
    if (!Array.isArray(value)) return []
    const normalized = []
    value.forEach(function(item) {
      if (typeof item !== "string") return
      const key = item.trim().toLowerCase()
      if (key === "" || normalized.indexOf(key) >= 0) return
      normalized.push(key)
    })
    return normalized
  }

  // Up to 3 opt-in custom actions assigned fixed numbers 7-9. Reserved built-in
  // keys, duplicates, non-objects and invalid/empty fields are dropped.
  function parseCustomActions(value, reservedKeys) {
    if (!Array.isArray(value)) return []
    const reserved = Array.isArray(reservedKeys) ? reservedKeys : []
    const seen = []
    const parsed = []
    for (let i = 0; i < value.length && parsed.length < 3; i++) {
      const item = value[i]
      if (!item || typeof item !== "object" || Array.isArray(item)) continue
      if (typeof item.key !== "string" || typeof item.label !== "string" || typeof item.command !== "string") continue
      const key = item.key.trim().toLowerCase()
      if (key === "" || key.length > 32 || !/^[a-z0-9][a-z0-9_-]*$/.test(key)) continue
      if (reserved.indexOf(key) >= 0 || seen.indexOf(key) >= 0) continue
      const label = item.label.trim()
      const command = item.command.trim()
      if (label === "" || label.length > 64 || command === "" || command.length > 1024) continue
      const rawIcon = typeof item.icon === "string" ? item.icon.trim() : ""
      const icon = rawIcon !== "" && rawIcon.length <= 8 ? rawIcon : "󰆍"
      seen.push(key)
      parsed.push({
        key: key,
        number: 7 + parsed.length,
        icon: icon,
        label: label,
        command: command,
        confirm: item.confirm === true,
        custom: true
      })
    }
    return parsed
  }

  // Visible action range for the footer hint (e.g. "1-6", "1-8", "1", or "").
  function actionRangeText(list) {
    if (!Array.isArray(list) || list.length === 0) return ""
    const nums = list
      .map(function(a) { return a && typeof a.number === "number" ? a.number : -1 })
      .filter(function(n) { return n >= 1 && n <= 9 })
      .sort(function(a, b) { return a - b })
    if (nums.length === 0) return ""
    const first = nums[0]
    const last = nums[nums.length - 1]
    return first === last ? String(first) : (first + "-" + last)
  }

  // Omarchy 4.5 replaced omarchy-system-logout/reboot/shutdown with `omarchy system <action>`
  // (lock kept its name). Use the old command when it exists, the new one otherwise, so the
  // buttons work on both.
  function systemCommand(action) {
    return "if command -v omarchy-system-" + action + " >/dev/null 2>&1; then omarchy-system-" + action
      + "; else omarchy system " + action + "; fi"
  }

  // omarchy-system-lock returns success even when the lock IPC to the shell failed (it
  // discards the reply and carries on with its cleanup), so when the shell can answer,
  // run it and ask for the real state (`omarchy-shell lock isLocked`, a read-only query):
  // fail unless it reports "true" within about 3 seconds. If the query command is
  // missing, exits non-zero or gives an unexpected answer, trust omarchy-system-lock's
  // exit status instead of always failing. A subshell keeps `exit` from skipping the
  // failure notification.
  readonly property string lockCommand: "( omarchy-system-lock || exit 1; command -v omarchy-shell >/dev/null 2>&1 || exit 0; for i in $(seq 20); do s=$(omarchy-shell lock isLocked 2>/dev/null) || s=; case \"$s\" in true) exit 0;; false) : ;; *) exit 0;; esac; sleep 0.15; done; exit 1 )"

  // Same commands and availability checks as the built-in Omarchy menu.
  readonly property var builtinActions: [
    { key: "lock",      number: 1, icon: "󰌾",  label: strings.t("action.lock"),      command: lockCommand,                confirm: false },
    { key: "logout",    number: 2, icon: "󰍃", label: strings.t("action.logout"),    command: systemCommand("logout"),   confirm: true },
    { key: "suspend",   number: 3, icon: "󰒲", label: strings.t("action.suspend"),   command: "systemctl suspend",       confirm: false },
    { key: "hibernate", number: 4, icon: "󰤁", label: strings.t("action.hibernate"), command: "systemctl hibernate",     confirm: false },
    { key: "reboot",    number: 5, icon: "󰜉", label: strings.t("action.reboot"),    command: systemCommand("reboot"),   confirm: true },
    { key: "shutdown",  number: 6, icon: "󰐥", label: strings.t("action.shutdown"),  command: systemCommand("shutdown"), confirm: true }
  ]
  readonly property var reservedActionKeys: builtinActions.map(function(a) { return a.key })
  readonly property var allActions: builtinActions.concat(customActions)
  readonly property string shortcutRange: actionRangeText(actions)

  // `confirm` accepts true (the three destructive defaults), false (none) or
  // an array of action keys to require confirmation for ([] for none).
  readonly property var confirmActions: {
    const value = setting("confirm", true)
    if (value === false) return []
    if (Array.isArray(value)) return normalizeActionKeys(value)
    return allActions.filter(function(a) { return a.confirm }).map(function(a) { return a.key })
  }

  // Suspend and Hibernate stay hidden (so unselectable) until the first successful
  // probe; a cached answer from the previous probe stays visible while it re-runs.
  property bool probeDone: false
  property bool reprobe: false
  property bool staleProbe: false
  property int probeRunId: 0
  property int lastHandledProbeRunId: 0
  property bool suspendAvailable: false
  property bool hibernateAvailable: false
  property int uptimeSeconds: -1
  readonly property string uptimeText: formatUptime(uptimeSeconds)

  function formatUptime(seconds) {
    if (seconds < 0) return ""
    const totalMinutes = Math.floor(seconds / 60)
    if (totalMinutes <= 0) return strings.t("uptime.zeroMinutes")
    const days = Math.floor(totalMinutes / 1440)
    const hours = Math.floor((totalMinutes % 1440) / 60)
    const minutes = totalMinutes % 60
    const parts = []
    if (days > 0) parts.push(strings.tn("uptime.day", days).arg(Commons.I18n.formatNumber(days)))
    if (hours > 0) parts.push(strings.tn("uptime.hour", hours).arg(Commons.I18n.formatNumber(hours)))
    if (minutes > 0) parts.push(strings.tn("uptime.minute", minutes).arg(Commons.I18n.formatNumber(minutes)))
    return parts.join(", ")
  }

  readonly property var actions: allActions.filter(function(a) {
    if (disabledActions.indexOf(a.key) >= 0) return false
    if (a.key === "suspend") return probeDone && suspendAvailable
    if (a.key === "hibernate") return probeDone && hibernateAvailable
    return true
  })

  // Fresh-press guard for the confirmation dialog: the Enter that opened it may still be
  // held (auto-repeating), and must not confirm.
  property bool confirmArmed: false

  property int selectedIndex: 0
  property bool cursorActive: false
  property var pendingAction: null

  readonly property color fg: root.bar ? root.bar.foreground : Commons.Color.foreground
  readonly property string fontFamily: root.bar ? root.bar.fontFamily : ""

  // The bundled icon.svg bakes in a rose-orange gradient. Recolour it with the
  // active theme's accent instead, so the button follows every theme.
  //
  // Recolour by flattening RGB to white and colorizing, not with a threshold
  // mask: a mask makes partially covered edge pixels opaque, which turns the
  // ring's thin strokes jagged at bar size. The SVG is decoded above physical
  // resolution so the downscaled edges keep their antialiasing.
  component ThemedIcon: Item {
    id: themedIcon
    property color color: Commons.Color.accent

    Image {
      anchors.fill: parent
      source: Qt.resolvedUrl("icon.svg")
      sourceSize.width: Math.ceil(width * Screen.devicePixelRatio * 2)
      sourceSize.height: Math.ceil(height * Screen.devicePixelRatio * 2)
      fillMode: Image.PreserveAspectFit
      smooth: true
      mipmap: true
      // contrast -1 leaves 0.5 * alpha; brightness 0.5 brings it back to alpha.
      // The alpha itself is never thresholded.
      layer.enabled: true
      layer.smooth: true
      layer.effect: MultiEffect {
        autoPaddingEnabled: false
        contrast: -1
        brightness: 0.5
        colorization: 1
        // Colorization strength comes from the color's alpha, so keep that at 1
        // and apply theme transparency to the result.
        colorizationColor: Qt.rgba(themedIcon.color.r, themedIcon.color.g, themedIcon.color.b, 1)
        opacity: themedIcon.color.a
      }
    }
  }

  function refresh() {
    if (probe.running) {
      reprobe = true   // an in-flight probe may predate a settings change
      staleProbe = true
    } else {
      startProbe()
    }
  }

  function startProbe() {
    probeRunId += 1
    staleProbe = false
    probe.running = true
  }

  function applyProbeOutput(rawText, exitCode, runId) {
    if (reprobe || staleProbe || runId <= lastHandledProbeRunId) return
    lastHandledProbeRunId = runId
    if (exitCode !== 0) {
      suspendAvailable = false
      hibernateAvailable = false
      uptimeSeconds = -1
      probeDone = false
      return
    }
    const lines = String(rawText || "").trim().split("\n")
    const flags = (lines[0] || "").split(" ")
    const ok = flags.length === 2 && /^[01]$/.test(flags[0]) && /^[01]$/.test(flags[1])
    suspendAvailable = ok && flags[0] === "1"
    hibernateAvailable = ok && flags[1] === "1"
    const parsedSeconds = parseInt(lines[1] || "", 10)
    uptimeSeconds = !isNaN(parsedSeconds) && parsedSeconds >= 0 ? parsedSeconds : -1
    probeDone = ok
  }

  function trigger(action) {
    if (!action || root.actions.indexOf(action) < 0) return
    if (root.confirmActions.indexOf(action.key) >= 0) {
      root.pendingAction = action
      return
    }
    run(action)
  }

  function run(action) {
    root.pendingAction = null
    root.close()
    if (root.bar) root.bar.run(root.withFailureNotice(action))
  }

  // Actions run detached (a logout or shutdown must outlive the shell), so there is no exit
  // status to read here. Instead the command itself raises a notification when it fails,
  // and the panel does not just close and leave you guessing.
  function withFailureNotice(action) {
    return "{ " + action.command + "; } || { command -v notify-send >/dev/null 2>&1 && notify-send -u critical "
      + Util.shellQuote(strings.t("notify.title")) + " "
      + Util.shellQuote(strings.t("notify.failed").arg(action.label)) + "; }"
  }

  function actionByNumber(n) {
    for (let i = 0; i < root.actions.length; i++) {
      if (root.actions[i].number === n) return root.actions[i]
    }
    return null
  }

  function moveCursor(dy) {
    if (root.actions.length === 0) return
    root.selectedIndex = (root.selectedIndex + dy + root.actions.length) % root.actions.length
  }

  onActionsChanged: {
    if (selectedIndex >= actions.length) selectedIndex = Math.max(0, actions.length - 1)
    // If an action is hidden while its confirmation is open, drop the pending action.
    if (pendingAction && actions.indexOf(pendingAction) < 0) pendingAction = null
  }

  onConfirmActionsChanged: {
    if (pendingAction && confirmActions.indexOf(pendingAction.key) < 0) pendingAction = null
  }

  onProbeTimeoutMsChanged: refresh()

  onOpenedChanged: {
    if (opened) {
      refresh()
      selectedIndex = 0
      cursorActive = false
    } else {
      pendingAction = null
    }
  }

  onPendingActionChanged: {
    if (pendingAction) {
      confirm.selectedIndex = 0   // Cancel; never preselect the destructive button
      root.confirmArmed = false
      armTimer.restart()
      // After the dialog is visible: focus on an item that is still hidden does nothing.
      Qt.callLater(function() { confirmKeys.forceActiveFocus() })
    } else {
      armTimer.stop()
      root.confirmArmed = false
      keyCatcher.forceActiveFocus()
    }
  }

  Process {
    id: probe
    command: ["bash", "-c",
      "t=" + root.probeTimeoutSec + "; " +
      "d=0; command -v omarchy-sleep-disabled >/dev/null && timeout \"$t\" omarchy-sleep-disabled && d=1; " +
      "s=1; [ \"$d\" = 1 ] && s=0; command -v omarchy-toggle-enabled >/dev/null && timeout \"$t\" omarchy-toggle-enabled suspend-off && s=0; " +
      "h=0; [ \"$d\" = 0 ] && command -v omarchy-hibernation-available >/dev/null && timeout \"$t\" omarchy-hibernation-available && h=1; " +
      "echo \"$s $h\"; awk '{print int($1)}' /proc/uptime 2>/dev/null || true"]
    onExited: function(exitCode, exitStatus) {
      if (root.reprobe) {
        root.reprobe = false
        root.startProbe()
      } else {
        if (exitCode !== 0 && !root.staleProbe && root.lastHandledProbeRunId < root.probeRunId) {
          root.applyProbeOutput("", exitCode, root.probeRunId)
        }
        root.staleProbe = false
      }
    }
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: root.applyProbeOutput(text, 0, root.probeRunId)
    }
  }

  // Refresh only the uptime label while the panel stays open. The timer binding stops
  // it on close, so no background timer runs while the panel is hidden.
  Process {
    id: uptimeProbe
    command: ["awk", "{print int($1)}", "/proc/uptime"]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        if (!root.opened) return
        const parsedSeconds = parseInt(text.trim(), 10)
        if (!isNaN(parsedSeconds) && parsedSeconds >= 0) root.uptimeSeconds = parsedSeconds
      }
    }
  }

  Timer {
    id: uptimeTimer
    interval: 60000
    repeat: true
    running: root.opened && root.showUptime
    onTriggered: if (!uptimeProbe.running) uptimeProbe.running = true
  }

  // The confirmation accepts Enter only after this delay, and never on auto-repeat.
  Timer {
    id: armTimer
    interval: root.confirmArmDelay
    onTriggered: root.confirmArmed = true
  }

  Component.onCompleted: refresh()

  // ---- Keep the button at the far right edge of the bar ----
  // Omarchy appends newly enabled widgets to the end of a section and has no
  // manifest field for a fixed slot, so watch the layout and move back to the
  // last slot of the right section whenever something lands after us. On by
  // default; "pinned": false turns it off. Only acts while the button is on the bar.
  function entryId(entry) {
    return typeof entry === "string" ? entry : (entry && entry.id ? String(entry.id) : "")
  }

  function ensurePlacement(text) {
    if (!root.pinned || !root.bar) return
    let config
    try { config = JSON.parse(text) } catch (e) { return }
    const layout = config && config.bar && config.bar.layout
    if (!layout) return
    // Every section Omarchy 4.5 has: left, centerBegin, center, centerEnd, right and tray.
    const inBar = Object.keys(layout).some(function(section) {
      return Array.isArray(layout[section]) && layout[section].some(function(e) { return entryId(e) === root.moduleName })
    })
    if (!inBar) return

    const right = (Array.isArray(layout.right) ? layout.right : []).map(entryId)
    if (right.length > 0 && right[right.length - 1] === root.moduleName) return
    const others = right.filter(function(id) { return id !== root.moduleName }).length
    root.bar.run("omarchy bar move " + root.moduleName + " --section right --index " + others)
  }

  FileView {
    id: layoutFile
    path: Quickshell.env("HOME") + "/.config/omarchy/shell.json"
    watchChanges: true
    onFileChanged: reload()
    onLoaded: pinTimer.restart()
  }

  // Let a burst of layout writes settle before checking.
  Timer {
    id: pinTimer
    interval: 1500
    onTriggered: root.ensurePlacement(layoutFile.text())
  }

  implicitWidth: button.implicitWidth
  implicitHeight: button.implicitHeight

  BarIconButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    text: "󰐥"
    // The color icon; BarIconButton hides the glyph while iconComponent is set.
    iconComponent: Component {
      ThemedIcon {}
    }
    slotSize: Style.bar.statusSlot
    tooltipText: strings.t("panel.title")
    Accessible.role: Accessible.Button
    Accessible.name: strings.t("panel.title")
    Accessible.description: strings.t("panel.accessible")
    onPressed: function(b) { root.toggle() }
  }

  KeyboardPanel {
    id: panel
    anchorItem: button
    owner: root
    bar: root.bar
    open: root.opened
    focusTarget: keyCatcher
    contentWidth: panel.fittedContentWidth(Style.space(280))
    contentHeight: panel.fittedContentHeight(panelColumn.implicitHeight, Style.space(480))

    PanelKeyCatcher {
      id: keyCatcher
      anchors.fill: parent
      blocked: root.pendingAction !== null
      onMoveRequested: function(dx, dy) {
        if (!root.cursorActive) { root.cursorActive = true; return }
        if (dy !== 0) root.moveCursor(dy)
      }
      onActivateRequested: {
        if (!root.cursorActive) { root.cursorActive = true; return }
        root.trigger(root.actions[root.selectedIndex])
      }
      onCloseRequested: root.close()
      onTabRequested: function(direction) { root.switchPanel(direction) }
      onTextKey: function(t) {
        if (!/^[1-9]$/.test(t)) return
        const action = root.actionByNumber(parseInt(t, 10))
        if (!action) return
        root.selectedIndex = root.actions.indexOf(action)
        root.cursorActive = true
        root.trigger(action)
      }

      Column {
        id: panelColumn
        anchors.fill: parent
        spacing: Style.space(10)

        // ---- Header ----
        Item {
          width: parent.width
          implicitHeight: Math.max(heroIcon.implicitHeight, heroLabels.implicitHeight)

          ThemedIcon {
            id: heroIcon
            anchors.left: parent.left
            anchors.verticalCenter: parent.verticalCenter
            width: Style.font.display
            height: Style.font.display
            implicitWidth: Style.font.display
            implicitHeight: Style.font.display
            Accessible.ignored: true
          }

          Column {
            id: heroLabels
            anchors.left: heroIcon.right
            anchors.leftMargin: Style.space(14)
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            spacing: Style.space(2)

            Text {
              textFormat: Text.PlainText
              text: strings.t("panel.title")
              color: root.fg
              font.family: root.fontFamily
              font.pixelSize: Style.font.title
              font.bold: true
              width: parent.width
              elide: Text.ElideRight
            }

            Text {
              textFormat: Text.PlainText
              visible: root.showUptime && text !== ""
              text: root.uptimeText !== "" ? strings.t("panel.uptime").arg(root.uptimeText).toUpperCase() : ""
              color: Qt.alpha(root.fg, 0.72)
              font.family: root.fontFamily
              font.pixelSize: Style.font.caption
              font.bold: true
              font.letterSpacing: 1.2
              width: parent.width
              elide: Text.ElideRight
            }
          }
        }

        PanelSeparator { foreground: root.fg }

        // ---- Actions ----
        Column {
          width: parent.width
          spacing: Style.space(2)

          Repeater {
            model: root.actions

            CursorSurface {
              id: row
              required property var modelData
              required property int index

              readonly property bool destructive: root.confirmActions.indexOf(modelData.key) >= 0

              width: parent.width
              height: Math.max(rowIcon.implicitHeight, rowLabel.implicitHeight) + Style.space(14)
              hasCursor: root.cursorActive && root.selectedIndex === index
              foreground: root.fg
              accent: destructive ? Commons.Color.urgent : Commons.Color.accent
              Accessible.role: Accessible.Button
              Accessible.name: row.modelData.label
              Accessible.description: strings.t("action.shortcut").arg(row.modelData.number)

              Text {
                id: rowIcon
                textFormat: Text.PlainText
                anchors.left: parent.left
                anchors.leftMargin: Style.space(10)
                anchors.verticalCenter: parent.verticalCenter
                width: Style.space(22)
                text: row.modelData.icon
                color: row.hasCursor && row.destructive ? Commons.Color.urgent : root.fg
                font.family: root.fontFamily
                font.pixelSize: Style.font.iconLarge
                Accessible.ignored: true
              }

              Text {
                id: rowLabel
                textFormat: Text.PlainText
                anchors.left: rowIcon.right
                anchors.leftMargin: Style.space(10)
                anchors.right: rowShortcut.left
                anchors.rightMargin: Style.space(8)
                anchors.verticalCenter: parent.verticalCenter
                text: row.modelData.label
                color: row.hasCursor && row.destructive ? Commons.Color.urgent : root.fg
                font.family: root.fontFamily
                font.pixelSize: Style.font.body
                elide: Text.ElideRight
              }

              Text {
                id: rowShortcut
                textFormat: Text.PlainText
                anchors.right: parent.right
                anchors.rightMargin: Style.space(10)
                anchors.verticalCenter: parent.verticalCenter
                text: String(row.modelData.number)
                color: Qt.alpha(root.fg, 0.65)
                font.family: root.fontFamily
                font.pixelSize: Style.font.caption
                Accessible.ignored: true
              }

              MouseArea {
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onContainsMouseChanged: if (containsMouse) {
                  root.cursorActive = true
                  root.selectedIndex = row.index
                }
                // Select from `actions` by position instead of using the
                // delegate's modelData: a JS array used as a Repeater model
                // hands each delegate its own copy of the item, so identity
                // against root.actions fails and trigger() rejects the click.
                onClicked: root.trigger(root.actions[row.index])
              }
            }
          }
        }

        // ---- Keyboard shortcut hint ----
        PanelSeparator {
          visible: root.showShortcutHint
          foreground: root.fg
        }

        Text {
          textFormat: Text.PlainText
          visible: root.showShortcutHint && text !== ""
          text: root.shortcutRange !== "" ? strings.t("panel.shortcuts").arg(root.shortcutRange) : strings.t("panel.shortcutsNone")
          color: Qt.alpha(root.fg, 0.65)
          font.family: root.fontFamily
          font.pixelSize: Style.font.caption
          lineHeight: 1.2
          width: parent.width
          horizontalAlignment: Text.AlignHCenter
          wrapMode: Text.WordWrap
        }
      }

      // ---- Confirmation for logout / reboot / shutdown ----
      Item {
        id: confirmKeys
        anchors.fill: parent
        visible: confirm.opened
        Keys.onPressed: function(event) {
          // Held keys repeat: never act on a repeat, and ignore Enter until the dialog is armed.
          if (event.isAutoRepeat) { event.accepted = true; return }
          const isEnter = event.key === Qt.Key_Return || event.key === Qt.Key_Enter
          if (isEnter && !root.confirmArmed) { event.accepted = true; return }
          event.accepted = confirm.handleKey(event)
        }

        ConfirmDialog {
          id: confirm
          anchors.fill: parent
          opened: root.pendingAction !== null
          message: root.pendingAction ? strings.t("confirm.message").arg(root.pendingAction.label) : ""
          confirmText: root.pendingAction ? root.pendingAction.label : strings.t("confirm.fallback")
          foreground: root.fg
          fontFamily: root.fontFamily
          onCanceled: root.pendingAction = null
          onConfirmed: root.run(root.pendingAction)
        }
      }
    }
  }
}
