[Deutsch](https://github.com/Diegofuego871/ha-device-panel/blob/main/docs/MANUAL.de.md)

# Device Panel: Manual

All features in detail. The short version and the installation are in the [README](https://github.com/Diegofuego871/ha-device-panel/blob/main/README.md); if you prefer clicking to reading, take the [interactive tour](https://diegofuego871.github.io/ha-device-panel/docs/tour/).

## Contents

- [The four levels](#the-four-levels)
- [Overview and device list](#overview-and-device-list)
  - [Outages at a glance](#outages-at-a-glance)
  - [Search, filter, sort](#search-filter-sort)
  - [Your own view](#your-own-view)
- [Everything about one device](#everything-about-one-device)
  - [Statistics and history](#statistics-and-history)
  - [Signal and Bluetooth path](#signal-and-bluetooth-path)
  - [Battery with forecast](#battery-with-forecast)
  - [History of a device](#history-of-a-device)
  - [Sign of life of an entity](#sign-of-life-of-an-entity)
  - [Settings per device](#settings-per-device)
- [Notifications](#notifications)
  - [The principle](#the-principle)
  - [From outage to notification](#from-outage-to-notification)
  - [Where the notification goes](#where-the-notification-goes)
  - [The kinds of notifications](#the-kinds-of-notifications)
  - [Labels](#labels)
  - [Without online status](#without-online-status)
- [Magic Push: your own messages](#magic-push-your-own-messages)
- [Routines](#routines)
- [Updates](#updates)
- [HealthCheck services](#healthcheck-services)
- [App launcher and history](#app-launcher-and-history)
- [Settings in the panel](#settings-in-the-panel)
  - [Setup wizard](#setup-wizard)
  - [Learn more](#learn-more)
  - [Back up and restore](#back-up-and-restore)
- [AI assessment (optional)](#ai-assessment-optional)
- [Entities for automations](#entities-for-automations)
- [Dashboard cards](#dashboard-cards)
- [On the phone](#on-the-phone)
- [Good to know](#good-to-know)

## The four levels

The most important principle first, because it applies throughout the panel: you set a default once (**General**), change it for all devices of an **integration** or a **label**, and override it on a single **device** when needed. The more specific level wins: device before label before integration before general. Every setting says where its value comes from and can be reset to the level above.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/graphics/en/notification-levels.png" alt="Four levels General, Integration, Label and Device with an example and a table of what can be set where" width="900"></p>

What sits on which level and how an outage becomes a notification is explained in the chapter [Notifications](#notifications).

## Overview and device list

The top shows how many devices are online, who is offline right now and the outage pulse. Below, the list is grouped into offline, unstable and online devices. Every row shows status, connection, availability of the last 24 hours, device type, integration, battery, manufacturer and software. Type and connection type (Zigbee, Thread, Z-Wave, Matter, Bluetooth, Wi-Fi, Ethernet, network, cloud, USB) are detected automatically and can be corrected per integration or per device.

**Whole screen and menu button:** with Home Assistant 2026.9 or newer the panel is an own panel that reaches all the way to the bottom edge of the screen (no dark strip below it). Home Assistant then draws no header of its own; on the phone, or when the sidebar is hidden, a slim bar at the top holds the menu button of Home Assistant (with the dot for open notifications). With a visible sidebar, in kiosk mode, or when the app shows the sidebar itself, there is no bar. Full-screen windows on the phone start 44 px below the status bar and have rounded top corners, so their close button is within reach of the thumb. Older versions of Home Assistant keep the built-in iframe panel with its header and the strip at the bottom.

### Outages at a glance

Offline devices with the time they have been gone, unstable devices (three or more outages in 24 hours) and the outage pulse. Tapping the pulse lists the devices with outages, a point in the pulse shows who was gone then. Every 10 seconds a small measuring dot travels along the line. When three or more devices fail at once, the panel names the likely common cause, for example the integration or its hub.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/pulse.png" alt="Window with the outage pulse and the devices with outages in 24 hours" width="480"></p>

<details>
<summary><b>Search, filter, sort and your own view</b></summary>

### Search, filter, sort

Search runs over all columns. Filter chips narrow the list: warnings, offline, battery, charging, new devices, devices with their own settings, favorites, each connection type, and an area, an integration and a label filter (only while a device carries a label) and a battery-type filter (only with the column "Battery type" switched on) that combine with the chips. Hidden devices, integrations and device types are neither shown nor monitored. At the top of the section "Panel" in the settings, a button opens the page of the integration in Home Assistant. The language of the panel (automatic, English or German) and the accent colour can be chosen per user (Settings › Panel › General): Home Assistant or one of nine colours. The animations (measuring dot on the outage pulse, shooting star at the dot of the buttons) are on by default and can be switched off there as well.

### Your own view

The button "View" (phone: the row "Sorting & view") opens a dialog with two tabs. "Columns" (phone: "Sorting"): show or hide columns with the eye, drag them into any order, group the list or show it as one list; this applies per user, separately for desktop and phone. "Filter chips" (administrators only): hide, reorder and pin chips; this applies to all users. The list shows changes at once, but they only take effect with "Save"; on closing, the panel asks "Discard changes?". A heart marks favorites (own chip), and in the settings under "Panel" › "General" you can make the panel your own start page in Home Assistant (browser and Companion app).

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/columns.png" alt="Dialog View with the tabs Columns and Filter chips, eye and drag handle" width="560"></p>

</details>

## Everything about one device

A tap on a device opens a pop-up with everything about it.

- **Statistics:** availability, outages, signal and battery as tiles; each tile opens its history
- **Details:** connection, integration, manufacturer, model, software and all entities
- **Actions:** rename, favorite, hide, open in Home Assistant, and start an update if the device offers one
- **Tabs:** Overview, Switches, Settings, Entities, Magic Push and Routines. The tab "Switches" is off by default and is switched on in the settings (Devices in the panel › What the panel shows; a plain switch, then it appears for every device with something switchable). Magic Push and Routines can be switched off in the settings (sections "Magic Push" and "Routines"); by default each shows only for devices that appear in it (a routine, or at least one Magic Push notification), because both are also set up centrally; a second switch per tab shows it for every device

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/popup.png" alt="Device pop-up with statistics, connection and device details" width="640"></p>

<details>
<summary><b>More about the device pop-up</b></summary>

A tap on a device opens a pop-up with availability, outages, signal and battery as tiles, plus connection, integration, manufacturer, model, software and all entities. If the device has something to switch (light, socket, shutter, lock, climate and more), the tab "Switches" (switched on in the settings, off by default) shows it as tiles with symbol and state; a tap opens the Home Assistant controls (dimming, colour, position). The device can be renamed (in Home Assistant, entity IDs stay), marked as a favorite, hidden, and opened on its page in Home Assistant. The pop-up has buttons to open the device page and the integration page in Home Assistant. If the device offers an update, the line "Update to X available" in the tile "Software" starts it (administrators only): a window shows the versions and release notes (if the integration provides them), optionally "Create a backup first", asks once more and then shows the progress. Outage notifications for this device rest during the update and for 5 minutes after it. The tabs "Switches" and "Entities" always have the same search field (name, entity ID or state). At the end of the tab "Entities" two buttons copy the link to exactly this device (and an app link for the Home Assistant app). A warning names its reason in the header. If a device is down, its battery tile shows the last value before the failure, dimmed and with its age (for display only, it triggers no warning).

### Statistics and history

Each tile opens a window with 24 hours, 7 or 30 days, 3, 6 or 12 months. Availability shows every outage with start, end and duration and the outages per day.

### Signal and Bluetooth path

The signal history shows the median as a line and the range from worst to best value as an area, with the warning threshold of the device. It comes from the recorder or, for ZHA, Bluetooth, Thread (Matter) and unrecorded sensors, from the panel itself. For a Thread device the panel reads the neighbour table of the device (the strongest neighbour, for an end device its parent), since Home Assistant offers no entity for it. A Thread end device gets the card "Connected via" like the Bluetooth card (the router it is attached to, share, average and the changes of the parent router), a Thread router the card "Neighbours" with the current table; in the pop-up the role (router, leader, end device, sleepy end device, bridge) stands as a second line under "Thread", and "Connected via" names the router; if that router is a device of the panel, a tap on the tile opens it; a Thread router, which has no single parent, shows the tile "Strongest neighbour" instead. The same holds for Bluetooth: the tile "Connected via" names the proxy or adapter by its device in Home Assistant and opens it if the panel shows it. Bluetooth devices also get the card "Receivers": a bar shows through which receiver (Bluetooth adapter or proxy) the device was heard, gaps are hatched, and one row per receiver gives its current value and age, share and average signal in the period plus the latest switches (receiver names without addresses). If the device was heard for a longer time through a much weaker receiver, a hint says so. The panel records this path itself, from the update on. The rows show which receivers hear the device right now ("now -76 dBm · 8 s ago", renewed every few seconds); the one whose value counts is marked "✓ counts". Key figures stand as tiles on top, all notes (source, median, gaps) behind one info button. To keep single reports from deciding, the signal shown for Bluetooth, ZHA and unrecorded sensors, and with it "weak", is the median of the last 5 minutes (the window says so). If a device changes its receiver very often (more than 1000 changes), every change is kept for 7 days, then the predominant receiver per hour and, after 31 days, per day.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/signal-via.png" alt="Section Connected via with receivers, share and switches" width="560"></p>

### Battery with forecast

The battery history reaches back up to 12 months, with the battery change marked. The forecast calculates from the last battery change (at most one year) up to the warning threshold of the device, and says how sure it is.

**Battery type:** which battery a device needs (for example "CR2032" or "2× AAA") is shown by the tile "Battery type" in the overview of the device window, with its source in small print below. Three sources, in this order: an own value (device popup › Settings › Battery, field "Battery type") always comes first. Without one, the value of [Battery Notes](https://github.com/andrew-codechimp/HA-Battery-Notes) applies if it is installed (the panel only reads it, it changes nothing in Battery Notes). Without Battery Notes the public library applies (more than 2000 devices; the community maintains it in the Battery Notes project, MIT licence). Device Panel keeps a checked copy in its own repository (`data/battery_library.json`), which a GitHub workflow syncs with the source every day; a broken or heavily shrunk version is not taken over. Own entries are added for devices that are missing there or listed under another name (`data/battery_library_own.json`, for example devices via Matter); they are merged during the sync. If your device is missing, report it in the [issue tracker](https://github.com/Diegofuego871/ha-device-panel/issues) with manufacturer and model as shown in the device window, and the battery type. The panel loads only this copy, once a day, and matches devices by manufacturer and model; if several entries disagree, none applies. Nothing is sent. If the download fails (no network, file unreachable or broken), the last loaded version stays in use, also after a restart; the panel tries again after an hour, and while the failure lasts at growing intervals up to once a day. The switch "Public library" (Settings › Monitoring and notifications › Battery, default: on) turns the download off; below it you see how many devices the library knows and when it was loaded, or after a failure the reason and the version that stays in use. The inherited value shows in grey in the empty field, the pill next to it names the source ("Battery Notes" or "Public library"); clear the field and the inherited value applies again. If no entry matches by itself (for example because manufacturer or model are named differently via Matter), "Search the library" below the field opens a dropdown: search over manufacturer, model, model ID, hardware and type (all words must match, prefilled with the manufacturer of the device, entries of that manufacturer first); tapping a match takes over its type as own value (applies with "Save"). If Battery Notes is installed, the search loads the library once when needed, as long as the switch "Public library" is on. The list has a column "Battery type" for it (on the phone the field of the card), off by default (customize the view). Only while it is on does the filter chip "Battery type" appear: it shows only devices with the chosen types, for example all with CR2032 before buying batteries. The battery notification includes the battery type by default ("battery CR2032"); it can be deselected under Settings › Monitoring and notifications › Battery › "Content of the notification".

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/battery.png" alt="Battery history with battery change, warning threshold and forecast" width="480"></p>

### History of a device

One window with everything about a device: outages and returns with the duration, battery, charging, reception, updates, new devices, push, Magic Push messages and routine runs, by day. A bar chart shows the entries per day (per week for long periods, faults in red) and follows the chips and the search; a tap on a bar sets the period to that day. Chips filter by kind, a tap on a Magic Push row shows the message, a tap on a routine row its trace, and a tap on an entry like "back online after 9 min.: sending the notification" shows the push that went out (title, text, target and result). The tabs "Magic Push" and "Routines" keep their evaluation with key figures and chart. It opens with "History" at the top right of the device pop-up, and from the header of the overviews of Magic Push and routines for all devices.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/devicelog.png" alt="History of a device: list by day with chips for outage, reception, updates, Magic Push and routines" width="640"></p>

### Sign of life of an entity

In tab "Entities" the mark "Sign of life" shows which entities decide whether a device counts as offline. The mark is a button: a tap excludes the entity (dashed border, crossed out), another tap counts it again; "Save" applies the choice. That is how you keep a helper you attached yourself, which is always available, from hiding an outage.

### Settings per device

Every device can override the defaults in the tab "Settings" of its pop-up: its own "offline after" time, no online status or no monitoring (the same rows as for an integration), battery warning, signal warning, charging, and outage and online notifications switched off. Each row shows where the value comes from and what the default would be. A symbol next to the name in the list marks devices with their own settings.

</details>

## Notifications

Everything that notifies you follows one principle: you set a default once, change it for all devices of an integration (or of a label), and override it on a single device where needed. The more specific level wins; a label sits between the device and the integration.

### The principle

The graphic of the four levels is at the beginning of this manual: [The four levels](#the-four-levels).

- **General:** in the settings under "Monitoring and notifications", the default for all devices
- **Integration:** in the same place, tab "Integrations": a list of all integrations with what differs from the default, and a detail page per integration with its own tabs
- **Label (optional):** in the settings under "Monitoring and notifications", tab "Labels" (next to "Integrations"): a Home Assistant label gets the same tabs as an integration and applies to all devices that carry it, before the integration and after the device. With several labels the strictest one applies ("Do not monitor", then the longer time or the lower threshold)
- **Device:** in the pop-up of the device, tab "Settings": only this device, with the origin of every value
- **Origin:** every setting says where it comes from (default, integration, label or device), and a chip "Own setting" filters devices that have their own values (the small marks next to the device names are off by default; the switch "Marks for own settings" is in the view); in the settings they can be reset one by one or all at once

### From outage to notification

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/graphics/en/notification-flow.png" alt="Six steps from the outage of a device to the notification, with the level that decides each step" width="900"></p>

<details>
<summary><b>More about outage notifications</b></summary>

- **Two times, not added:** "Offline after" (default 2 minutes) decides when the panel shows the device as offline, "Report only after" decides when the notification is sent; both run from the start of the outage, and the second cannot be shorter than the first; both can be set globally, per integration and per device
- **Unstable:** a device that is online but had a number of outages within 24 hours (default 3) counts as unstable; "Unstable from" can be set globally, per integration, per label and per device
- **Connectivity sensor:** a connectivity sensor (for example "Cloud" on a Shelly or "Android Auto" on a phone) alone decides whether a device is online. "Connectivity sensor counts" switches that off globally, per integration, per label or per device; then the other entities of the device count. In the tab "Entities" a connectivity sensor that does not count is locked and a tap names where it was switched off
- **Offline when silent:** some sensors simply keep their last value when the battery is empty and never become "unavailable". With "Offline when silent" (off by default) a device counts as offline when none of its liveness entities has reported anything for a set time (10 minutes to 12 months, entered as value and unit: minutes, hours, days, months). Every report counts, also one with an unchanged value; the outage starts at the last report and only ends with the next real one, also across a restart of Home Assistant (the panel keeps its own list of the last reports). It can be set globally, per integration, per label and per device (device > label > integration > global). The tile "Last reported" in the device window and the table column "Last reported" (hidden by default, sortable; on the phone as a card field and sorting) show how long each device has been silent, which helps to choose the time; a tap on the tile leads to the tab "Entities", where the entity that reported last lights up briefly. The rule only works for integrations that also write unchanged values to Home Assistant.
- **One message per integration:** when several devices of one integration go offline together (default from three, adjustable), there is one message for that integration instead of many; the notification waits up to a minute for more devices, and the return is combined the same way
- **Quiet time:** one global quiet time with its own times per weekday holds the chosen kinds of notifications (selectable per kind, including Magic Push and the status app) and sends them afterwards as one summary or one by one; critical Magic Push messages always come at once
- **Back up and restore:** all settings (notifications, display, per device, AI, optionally routines and Magic Push) into one file and back, with a preview of what would change, a note for anything missing (device, integration, push target) and an undo; no credentials or tokens in the file, with one exception: the section "Notifications and monitoring" contains the ping addresses of your HealthCheck services. Anyone who knows an address can fake signs of life, so only pass the file on without this section
- **Back online:** "Back online" with the duration of the outage replaces the outage message
- **Recipient groups (administrators):** several recipients under one name, for example all phones of the family, as an own Home Assistant service `notify.<name>` that you can choose as a target everywhere (also in automations). Settings › Monitoring and notifications, at the top of "General" (and in the setup assistant, step "Notifications", the same window). A call goes to every member on its own, so a phone that is off never holds the others up; a name that already exists as a service is refused, and the name is fixed once created. Groups that Home Assistant itself knows (from its configuration) are listed read-only with a filter "Own" / "Home Assistant"
- **Push actions of an outage message:** open the device in the panel, mute the device for 24 hours, or pause its monitoring until it is online again (as buttons under the notification in the Companion app). Your own Magic Push messages can carry push actions too, see "Magic Push"
- **Persistent notification:** optionally also one message in Home Assistant while devices are offline, per integration

</details>

<details>
<summary><b>Where the notification goes and the kinds of notifications</b></summary>

### Where the notification goes

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/graphics/en/notification-targets.png" alt="One push target for everything, an own target per tab, Magic Push and routines choose their recipient themselves" width="900"></p>

- **One push target:** a notify service, group or notify entity for all messages
- **Own target per tab:** outage, battery, charging, new devices, updates, panel updates and routines can each send to another recipient
- **Look:** every notification shows the icon of its integration and an emoji that you can change per kind; each title starts with a fitting emoji

### The kinds of notifications

Each kind has its own tab in the settings. Outage, battery, charging, new devices and signal are also tabs of every integration, and outage, battery, charging and signal tabs of every device (a device only shows the tabs it has something for: without a battery there is no battery or charging tab, without a signal reading no signal tab), so the levels apply to each of them. A label has the same tabs as an integration, plus "Updates" and "Type".

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/settings-outage.png" alt="Tab Outage: offline after, report only after, detection and message" width="560"></p>

- **Outage and back online:** push, persistent notification and group message, with start, duration, area and integration
- **Battery:** once per device when it falls below the threshold (default 15 %, from 1 to 50 %), immediately or as a daily summary, with a persistent notification of all affected devices (name, level, area and, if known, battery type); the content is selectable (level, area, integration, manufacturer / model, battery type), default: level, area and battery type (new installations also start with the integration), for example "8 % · Hallway · battery CR2032" (a rechargeable battery shows as "Rechargeable"; without a known type the item is left out)
- **Charging:** while a device charges, its pop-up shows a wide tile "Charging" above the statistics: level, a bar with the target ("Full from"), the time left (the same estimate as the live activity, shown once it holds, until then "Time left follows ...") and the time it will be done; the battery tile says "charging · 25 min left". If you enter the battery capacity of the device in watt-hours (device pop-up › Settings › Battery, shown as soon as the device can be charged), the tile also estimates the power that goes into the battery, and the overview shows a small tile with the capacity. The last 20 charges of a device are kept: the tile "Charges" in the statistics opens a window with the chosen charge as a curve (level, and with a capacity the power in watts), duration, average and peak power, and the charges by date (administrators only). A charge counts if the curve rises cleanly (noise and temperature are left out); a device with its own charging display records start and end exactly by it. Only devices the panel knows as rechargeable are recorded; under Settings › Charging of the device, "Record charges" can be set to automatic, on or off. Push when a device is fully charged ("Full from", default 100 %) or the charge stops early, off by default and only for rechargeable devices; devices that charge right now get the chip "Charging" with a green mark and a charge bar
- **Live activity:** optionally the charge progress on the lock screen (iPhone, live activity) or as a live update (Android 16), with quiet updates and, once it is reliable, an estimate of when the target is reached ("done around 14:35"), off by default If you swipe it away on the iPhone, it stays away until the next charge (not detected within the first minute; for a group it applies to the whole group)
- **New devices:** a collecting window, then one message with all devices that appeared; the device carries a "New" mark for three days
- **Update reminder:** daily, weekly or immediately for updates of Home Assistant, add-ons, Marketplace and device firmware (every kind by default), adjustable per app, per integration and per firmware, optionally repeated while an update stays open; replaces two hand-made automations
- **Signal:** a warning threshold per connection type, per integration and per device (default weak below -80 dBm or LQI 61), also switchable off
- **Panel updates:** an optional push once per version when a new version of the panel is found or installed

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/integ-detail.png" alt="Detail of an integration with tabs for outage, battery, charging, new, signal and devices" width="560"></p>

</details>

<details>
<summary><b>Labels and devices without online status</b></summary>

### Labels

Labels are the labels you give devices in Home Assistant (Settings › Areas, labels & zones). They group devices across integrations, for example "often offline" for devices that should not trigger alerts.

- **Set up:** Settings › Monitoring and notifications › tab "Labels": the plus button picks a label (only labels that sit on at least one device); the detail page has the tabs of an integration plus "Updates" and "Type"
- **Order of precedence:** device › label › integration › global; a choice on the device always wins
- **Several labels:** the strictest applies: "Do not monitor" first, otherwise the longer time or the lower threshold; for type, connection type and notifications on or off, the label higher up in the list counts (move with "Move up" / "Move down")
- **In the panel:** the filter chip "Label" (multi-select, "No label", combines with the other filters) appears as soon as a device carries a label; the pop-up of a device shows "Same as label" and the origin "Label <name>"
- **Only devices:** labels on devices count, labels on entities do not; "Remove label" deletes the settings of the label and leaves Home Assistant untouched

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/settings-labels.png" alt="Settings, tab Labels: a label without online status with the rows Monitor, Watch online status and Offline after" width="560"></p>

### Without online status

Some devices report only now and then, for example Bluetooth sensors, and would look permanently offline. "Without online status" keeps them monitored for battery, charging, signal and updates, but they get no online status, no outages, no outage statistics and no outage notifications.

- **Where:** the same rows in an integration, in a label and in the Settings of a device pop-up: "Monitor" above the tabs (it applies to all of them; switched off, the tabs for outage, battery, charging and signal disappear) and "Watch online status" and "Offline after" in the tab "Outage". "Watch online status: off" means the same everywhere. On a device, an own time switches the status on again
- **Pause:** a device can be taken out of monitoring for a while (for example garden devices over the winter): in the line of "Monitor" in the device pop-up, the chip "Pause …" opens a window with "Until online again" (ends by itself when the device is reachable again) or "Until date" (1 month, 3 months, 1 April or your own date). While paused the device stays in the list with the pill "Paused until …" and, like "Monitor: off", has no outages, battery warning, statistics or messages; the end is logged and the monitoring starts again. The message about a failed device also has a button "Pause until online", and the pop-up of a failed device offers "Pause" right in its header. A filter chip "Paused" (only if a device is paused) lists them.
- **Order of precedence:** device › label › integration; with several labels the strictest applies: "Do not monitor", then "No online status", then a time
- **In the panel:** a grey ring instead of the dot, a row in the availability tile ("N without online status") and the filter chip "No online status" (can be hidden and moved like all chips)
- **Setup wizard:** in the step "Notifications", tab "Outage", a ring switch per integration and device, and the switch on the card of a label

</details>

## Magic Push: your own messages

Your own notifications per device without an automation, in the tab "Magic Push" of the device. In the settings (section "Magic Push") you switch the tab on or off, choose whether it shows only for devices with a notification (default) or for every device, and set a default recipient for new notifications (default: the target from "Monitoring and notifications"; existing notifications stay as they are).

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/magic-tab.png" alt="Tab Magic Push of a device with two messages" width="560"></p>

<details>
<summary><b>How Magic Push works</b></summary>

- **Any value:** pick a value of the device, or any entity of Home Assistant that stays tied to the device
- **When:** above, below, is, or changes; several conditions linked with And/Or and groups; for how long it must hold; how long it must stay normal before it resets, and at which value
- **Recipient:** any notify target, optionally as a critical notification with a volume from 1 to 10, and how often to repeat
- **Time of day as a condition:** a time ("10:00") or a time window "from to" (also past midnight; it needs a device condition), on chosen weekdays; a time alone (a reminder without a device state, for example every Monday at 10:00) or combined with the state of devices by "and" / "or"
- **Send at a time of day:** instead of "immediately", a message can be held back until a time of day (for example "change the filter" at 10:00); it arrives at the next occurrence of that time if the condition still holds, is dropped if the value is back to normal before, and can repeat daily at that time
- **Preview:** shows the logo of the integration of the device, as the real message carries it
- **Push actions:** a switch in the step "Text" adds up to three actions to the message; each shows as a button under the notification on the phone. Each has a title (the same variables as in the text, offered as chips right at the title, plus `{action}`, which stands for the chosen kind: "Acknowledge", "Open", "Remind tomorrow 08:00" or the name of the routine; new push actions start with it, and you can change or delete it) and a kind: **Routine** (a searchable list of all routines; the tap runs it, and a follow-up notification says how it went), **Remind** (the message comes again after 15 minutes, 1 hour or tomorrow at a time you choose (preset 08:00), with the value valid then, as long as the condition still holds; reminders survive a restart), **Open** (the device in the panel or in Home Assistant) or **Acknowledge** (confirms the message; no repeat until the device is back to normal). What a tap does comes from the saved message, never from the notification, so a forged tap starts nothing. A button is valid for 7 days and only while the message is switched on; afterwards the log says "expired". The notification "back to normal" carries none. They are part of the backup
- **Text:** title and content with variables that fit the value (name, value, unit, threshold, area and more), a preview and a look back at the last 24 hours before you save
- **Assistant:** opens in its own window (full screen on the phone), five steps: conditions, how long, delivery, text, name
- **Overview:** the app "Magic Push" (in the launcher) opens a window with all messages of all devices, one card per device, with search and filter; if several devices are visible all cards are collapsed (also while searching), with one message its switch sits in the header, with several each message gets a slim row with a switch, and expanded the area and "Open device" stand below the name; "New message" at the bottom adds one (choose the device first, then as in the device pop-up)
- **History:** one window for everything about a device. Open it with the button "History" at the top right of the device pop-up (left of the heart), from the cards and links of Magic Push and routines, or from the header of the overviews of Magic Push and routines (for all devices). Three tabs: **"All"** lists events, outages (with duration), battery, charging, updates, new devices, push, Magic Push and routines of the device (or of all devices) in one list by day, with chips that only show kinds that have entries, search and a tap on a Magic Push row for the message as sent or on a routine row for its trace. **"Magic Push"** and **"Routines"** keep their evaluation: every message or run with date, kind, title and text as it was sent, value, recipient and what became of it (sent, held back, failed). Period 7 days to 12 months or your own dates, key figures, a bar chart (per day, per week for long periods; a tap on a bar picks that day), choice, search, a download of the selection (also the way to copy it) (tab, period, chips, search; "All" without a filter is everything stored) as a text file. Reception appears too: the panel writes an entry when a device turns weak and when it is fine again (checked every 5 minutes, a change counts after two checks in a row). Kept as long as there is room: at most 5000 entries per message and 30 MB for all together (adjustable under Panel › Storage)

</details>

## Routines

Switches an entity of a device once or on a schedule, without an automation.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/routine-tab.png" alt="Tab Routines of a device with a routine" width="560"></p>

<details>
<summary><b>What routines can do</b></summary>

- **What:** pick the entity and the action (on, off, toggle; **press** for buttons, which like a scene has nothing to switch back; **set** for numbers and selections such as the brightness of a display, which goes back only "as before"), optionally switch back after a while. Added through the overview "All routines", the first page is "Device, group or scene?": next to devices there are **scenes** (action "Activate", nothing to switch back) and **groups** (for example a light group, behaves like a single lamp), both without a device; the first page lists every device, group and scene as a row of its own, with a filter on top (All, Devices, Groups, Scenes) and a small pill on groups and scenes, and the search finds them by their name; a chosen scene needs no further page "What", a chosen group only asks for the action
- **As a timer:** "When" › "In …" lets a routine run out once after a duration (10 seconds to 7 days), "Switch back" › "After a time" switches back after a while, and a trigger with "met for at least" starts over each time it occurs. So a charger, for example, switches itself off after 2 hours every time: trigger "Socket is on", at least 2 hours, action "off"
- **Several devices:** at the end of the page "What" (or "Options") the button "+ Add device" adds another device; the pages Device, What and Options repeat for it. The devices stand as cards in a fixed order, the one you edit is open. Each device has its own action, options and "Then" (off or as before); time or trigger, switching back (when), push, on/off and name are shared. Up to 10 devices. All are switched at once, a failure does not stop the others (the log then says "partly switched"). The routine shows in the tab and card of every device it contains, collapsed as before, expanded with a row per device
- **Options:** if the entity can be set when it is turned on, a page of its own follows: light brightness, colour temperature and colour; shutter position; climate target temperature and mode; media volume; fan speed. A preview shows the result (the lamp lights in the chosen colour), nothing is switched by it, and "Run now" tries the real strength; without a setting everything stays "as last used"
- **Switch back:** after a while back to "off" (the opposite) or "as before": the routine remembers the scene right before switching (for example brightness and colour) and restores it, so a lamp can be briefly brighter and then as it was. Own page "Switch back": never, after a duration, at a time or by a trigger (for example on at 20:00, off when the rain sensor is dry), with "at the latest after" as a safety net. Changing such a trigger to something else while the routine is waiting for it ends the waiting: the device stays as it is and the routine reacts to its next trigger again (with "at the latest after" it still switches back at that time)
- **When:** in X minutes, once at a date and time, or repeating daily, weekly on chosen weekdays or monthly, with a check of the next runs before you save; or **by a trigger** instead of a time: any entity, "above" / "below" / "is" / "changes", several conditions with "and" / "or" like Magic Push, "holds for at least", an optional time window (also across midnight), a pause after switching and "only once". Every time has quick choices and a field for your own time (the pause not below 1 minute). It switches only when the condition is newly met
- **List:** every row shows when the routine runs next; a switched-off routine says "Off" in bold and, behind it, when it would run ("next run would be tomorrow 10:00").
- **Test:** a button "Run now" tries the chosen switch
- **Reminder:** optionally a push at the moment it switches, with a preview and its own recipient; for a routine with a switch back the push can carry the push action "Switch back now" (a button under the notification that runs the switch back right away, as long as it is still waiting)
- **Runs in Home Assistant:** with its time zone, so a routine also fires with the panel closed and after a restart (within a catch-up window you set), and "Pause all routines" is one switch, optionally "Pause until" (a chip next to the switch opens a small window with quick choices and your own date and time; afterwards all routines run again by themselves; a warning in the tab of every device shows the pause); a switching command that does not answer ends after 45 seconds
- **Overview:** the lightning bolt in the header (also in the launcher) opens all routines, one card per routine with the name you chose as its title (scenes and groups without a device included), with search and filter, edit, run, switch on or off, delete and favorites; at the very top the switch "Pause all routines" (same as in the settings, applies at once). If several routines are visible, all cards are collapsed (also while searching), with the switch in the head, so everything can be switched on and off without expanding; with exactly one it is open, except in the tab with the heart, where all are always collapsed. Expanded, the device, its area and "Open device" stand below the name
- **Tab in the device pop-up:** the same build as the overview: a search field and the filters All, Active, Off and Running (always there), each routine as a row with time, name, switch and arrow; with more than one routine all are collapsed (also while searching or filtering), with exactly one it is open. Expanded, the alarm-clock card with all actions (edit, run, history, delete)
- **History and trace:** "History" on a card (it opens the history of the device with this routine already chosen as a chip; "All routines" lifts the filter; the history button in the header of the device) lists every run: date, trigger (time, trigger, by hand, switching back), action and result (executed, switched back, missed, paused, failed). Same period, chart, choice and search as for Magic Push. A row opens the **trace**: every step in order (trigger and delay, time window, remembered state, call with duration and result, planned switch back, message), copyable as text for troubleshooting. Kept as long as there is room: at most 5000 entries per routine and 30 MB for all together (adjustable)

</details>

## Updates

The app "Updates" (administrators) lists every open update Home Assistant knows in one window and starts them from there. Every row carries the logo of its integration.

- **What it lists:** devices (firmware), apps (add-ons), Marketplace, Home Assistant Core, operating system and Supervisor. A row without a device (app, Marketplace, Home Assistant) opens the dialog of Home Assistant with the release notes.
- **Choose:** chips by kind (Home Assistant, Apps, Marketplace) and by integration of the devices preselect, checkboxes refine, one button starts the selection after a confirmation, optionally with a backup first where the update supports it.
- **Queue:** the integration works the selection off in a queue, so it keeps running with the window closed: at most three updates at a time and one per integration.
- **Restarts:** updates that restart Home Assistant or the machine (Core, operating system) are never preselected, run last and alone, and only one of them per start. The confirmation says so; the view ends with the restart.
- **Outage messages:** during a device update the panel holds back that device's outage messages, during an app update those of all devices (devices may depend on the app), plus 5 minutes after it.
- **Launcher and reminder:** the icon in the launcher shakes and shows the number of open updates. The update reminder (Settings › Monitoring and notifications › Updates) covers every kind by default and opens this app when you tap it.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/updates.png" alt="Window Updates with chips by kind and integration and a selection" width="480"></p>

If a new version is available for a device, its tile "Software" in the pop-up gets an outline in the main color; a tap opens the update window of this device, and a running update shows its progress in the tile too.

## HealthCheck services

An external service such as [Healthchecks.io](https://healthchecks.io), [Cronitor](https://cronitor.io), [Better Stack](https://betterstack.com) or Uptime Kuma expects a heartbeat from Home Assistant at regular intervals. If Home Assistant, the network or the power is down, the heartbeat stays away and the service alerts you, which the panel cannot report itself.

- **Where:** Settings › Monitoring and notifications, the chapter "HealthCheck services" above "System alerts": "Add service" and "Show services". Up to five services, administrators only.
- **A service:** a name, the ping URL and an interval (1 minute to 24 hours). Known services (Healthchecks.io, Better Stack, Cronitor, Uptime Kuma) are recognised by the URL. Optionally a link to the dashboard of the service (for a recognised service the homepage is filled in, otherwise the field stays empty); it appears as a link in the details of the log.
- **Errors:** one URL suffix per service (for example "/fail" or "?state=fail"; suggested for known services, yours to change) and tick boxes for the cases that trigger it: device offline, backup failed, high load (CPU, memory, disk) and system stall. While a ticked case applies, the panel calls the URL with the suffix instead of the plain heartbeat; the end follows as a heartbeat. A box is greyed out when the notification for it is off or has no limit.
- **List:** "Show services" opens the list with search and sorting: one row per service with name, URL, recognised provider, ticked cases, last heartbeat and state, and round buttons for the log, "Send error", "Send OK", edit and remove (with a confirmation). A fold-out explains what the services are, with examples.
- **Test and log:** "Send error" and "Send OK" test the service. The log opens in a window like the device window (a drop-down to switch the service, shown only when there is more than one): tabs History, Response time and Service, seven periods from 3 hours to 1 year with a chart each (heartbeat, timeline, grids), key figures, response times and the list of events and all calls. The URL is shown in full to administrators and is part of the backup file (keep it private); it is never in the log.
- **On the overview (administrators):** the settings show the services as a traffic light (green dot with "All good", red dot and the message when something failed). When a service has failed, a red line appears under the outage pulse (name and reason, with several the number) and the tile opens the window "Outages in 24 h", where a section "Services" under the devices lists the services that failed now or in the last 24 hours (a tap opens the log). While everything runs, nothing is added.
- **Heart on the overview (administrators):** with at least one service, a heart with a pulse sits at the top left of the tile "Availability" (top right on the phone): green when all are fine, red and pulsing when one failed. A tap opens the log of the service (a single service, or exactly one failing), otherwise the list of services.
- **Backup:** the services are part of the backup (part "Monitoring and notifications") with URL, error suffix, ticked cases and interval, never with state or log.

## App launcher and history

A button in the header opens a launcher with useful pages, in the symbols and colors of the settings of Home Assistant. Administrators also find a power button there that restarts Home Assistant, always after a confirmation.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/launcher.png" alt="App launcher with favorites, Device Panel and Home Assistant pages" width="360"></p>

<details>
<summary><b>What the launcher offers</b></summary>

- **Pages:** routines, Magic Push and the history of this integration, pages of Home Assistant (automations, scenes, scripts, helpers, devices, entities, integrations, tools, the Marketplace with its violet shop icon and more; "Apps" and "Dashboards" are available too but hidden until you switch them on in edit mode; administrators only for the management pages)
- **Your own links and actions:** a page in Home Assistant, an external link that opens in a new browser tab (with its favicon as icon if you like), or an **action** that calls a Home Assistant service or a command of the interface (JSON data, optionally with a question first); optionally also as a button in the header of the settings; while it runs the symbol shows turning arrows, then a green check (or a red cross), and the result is written to the log
- **Colour and image of your own apps:** each own app can get one of the nine accent colours of the panel (or the default, your accent colour) and one of 50 images (including a unicorn, castle, crown, wizard hat, crystal ball, ghost, owl, telescope, flower and lighthouse); an app with a favicon has no colour. The choice is part of the personal launcher data (backup part "Personal settings of the users").
- **View and Settings:** two apps in the group "Device Panel" open the view settings (sorting, columns, filter chips) and the central settings, so everything is found in one place; both can be hidden because the header buttons lead there too
- **Favorites:** a heart marks up to five apps that get their own buttons in the header (on the phone the first two); by default these are Routines and Settings. The gear no longer sits there permanently, only when the app "Settings" is pinned; it cannot be hidden. If a restart is pending, the launcher button shows the red dot as long as Settings is not pinned. Every 10 seconds such a dot circles its button once as a comet: the dot itself is the head and stays visible, the tail follows it, it starts with a run-up, brakes before the end, flashes brightly on arrival and a ring spreads out (red, orange or blue like the dot; it can be switched off with the animations).
- **Edit mode:** sort by dragging, hide apps with the eye (History and Status stay visible, marked with a lock), grid or list; everything is saved per user
- **Status:** an app for administrators that shows whether the parts of the integration are running (routines, outage monitoring, battery, charging, reception history, Magic Push, new devices, updates: "running", "late" or "stopped"). If a part stops, you get a push (to the default target, or to a target you choose in the app) and an all-clear when it runs again; a stopped or late part has a button to restart just that part by hand. A red dot on the launcher button, or on the Status button if you pinned it, shows a fault; an orange dot shows that debug mode is on. Below the parts, the section "Last backup" shows when the last successful automatic backup finished (as on the backup page of Home Assistant; backups before app updates do not count) and how long it took; a tap opens the backup page of Home Assistant. Limit: if Home Assistant itself stands still, nothing can report it
- **Failed routines:** if a routine fails for good (after the retries), the shooting star flies at the Routines button (in the header, or at the launcher button if it is not pinned), the icon of the app "Routines" shakes in the launcher and carries the chip "Error". In the Routines window the shooting star circles the History button, and in the pop-up of the affected device its History button. History then opens on "Routines" with the filter "Failed". It stays for 24 hours or until you open the routine history once (from the device or the overview)
- **Updates:** an app for administrators (with a button "Check for updates" in its header that makes Home Assistant look again, like the one in its settings; the Marketplace is not asked by it, and a button "Restart Home Assistant" with a confirmation, like the launcher; after an update of an integration a notice "Restart needed" appears, when the version on disk differs from the one Home Assistant loaded) with every open update Home Assistant knows (devices, apps, Marketplace, Home Assistant Core, operating system, Supervisor) in one window. Chips by kind and by integration preselect, checkboxes refine the choice; updates that restart Home Assistant or the machine are never preselected, run last and alone, one per start; during an app update outage messages of all devices are held back, one button starts the selection after a confirmation (optionally with a backup first). The integration works the selection off in a queue, so it keeps running with the window closed: at most three updates at a time and one per integration. The window shows waiting, progress, restart, done and failed (with a button to try again). While an update is open, the icon in the launcher shakes and shows the number, and the launcher button shows a dot (shooting star) in the main color. If an integration needs a restart after an update (its files on disk are newer than the running code, whatever the source of the update), the dot is red with the tooltip "Restart needed: name" and the tile shows the text "Restart" at the top left (the number of open updates stays at the top right); for Device Panel itself the red dot sits on "Settings". While the launcher is open or an update is running, the number of open updates and the restart notice refresh every 3 seconds (otherwise every 10 seconds). A switch in the footer, "Restart Home Assistant afterwards" (off by default, for one start only), restarts Home Assistant by itself once all selected updates are done (not if one fails). It only appears when an integration from the Marketplace is selected, because firmware, apps and dashboard cards need no restart of Home Assistant, and not with an update that restarts anyway. The notification about new updates (by default for every kind) opens this window
- **History:** one window with everything, whichever way you open it: from the launcher (app "History") over all devices, from the device pop-up for that device, from the overviews of Magic Push and routines, and from Settings › Storage on the tab "System". Four tabs: "All" (everything that concerns a device), "Magic Push", "Routines" and **"System"** (entries without a device: start, errors, AI, push targets, status app, launcher; with chips for level and kind, search, copy and clear). The **debug mode** is switched on in the tab "System" (48 hours, also across restarts; debug entries of devices show up there too); while it is on, the icon of the app "History" shakes in the launcher like the one of the app "Updates"

</details>

## Settings in the panel

The gear (the pinned app "Settings", or the launcher) opens all settings in German or English, in sections. The version bar on top shows the installed and the newest version and updates via the Marketplace.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/settings-general.png" alt="Settings, tab General: target of the notifications and quiet time" width="640"></p>

<details>
<summary><b>All settings, setup wizard, back up and restore</b></summary>

- **Devices in the panel:** hide integrations, device types and single devices (hiding a device asks for confirmation first; under every integration the list says how many of its devices are not visible and why), set type and connection type per integration, see and reset devices with their own settings
- **Monitoring and notifications:** the tabs General (target of the notifications, quiet time), Outage, Battery, Charging, New, Updates, Signal, Integrations and Labels; each tab for a notification starts with a small overview (timeline and pills to switch it quickly)
- **Exceptions:** every tab of "Monitoring and notifications" (except "New devices" for devices) ends with the integrations and devices that differ from the default, with a reset (also under "Devices in the panel" › "Device settings")
- **View:** no longer in the settings but in the dialog "View" above the list (columns and sorting per user, filter chips for all); both tabs have their own "Save"
- **Routines and AI assessment:** pause, catch-up window, recipient; AI task and prompt
- **Status app:** whether the parts of the integration run, with push alerts and a restart button (also an alert when a Home Assistant backup fails or hangs beyond a longest duration (calculated from your last backups by default), and a message when it works again, at once or once a day at a time you set, and when CPU, memory or disk reach a limit you set, default 99 %, each for a minimum duration you set, default 3 minutes); below, small graphs for CPU, memory and disk of Home Assistant and the network traffic in and out (one graph with two lines, plus the sum per period; each with its own period: 24 hours, 7 days, 30 days, 3, 6 or 12 months), from the sensors of "System Monitor" or your own (CPU, memory and disk chosen from a searchable list of sensor entities, the network interface from a short list; switched-off sensors can be switched on with one button). Three tabs: "Services" (the parts), "System" (the graphs; the current values refresh every 3 seconds in every time range, graphs with 24 hours every 30 seconds, longer periods every 5 minutes; average and peak are correct in every time range: the average is weighted by time, the peak of CPU, memory and disk is the highest value the sensor had, the peak of the network is the highest rate averaged over one minute, which the panel records itself per hour for 12 months and marks with "since …" while the record is shorter than the range) and "Settings" (alerts, limits, sources; they only apply after "Save").
- **Panel:** three sub-tabs. "General": the panel as your start page in Home Assistant, the panel language ("Automatic" follows Home Assistant, or English / German; the names of the languages are written in the language selected), the accent colour and the animations (all only for you), the chapter "Back up and restore" (see below), the chapter "Setup wizard" (start it again, see below) and, at the very end, "Learn more". "Updates" (the version line with search and install stays at the very top of the settings): a check every time the settings are opened (at most once per minute), daily check at a set time (off on a new installation, on for existing ones), optional push, pre-releases and automatic installation via the Marketplace (you only restart Home Assistant yourself). **"Storage"**: everything the integration stores itself, with a bar of the total and the used size on every line. Chapter "Device histories": retention in days (7 to 365, default 1 year) and a limit in MB for availability and for reception (default 365 days, 20 MB and 50 MB; reception older than 31 days is kept as daily values); the battery history has no storage of its own, it comes from the recorder. Chapter "Sent notifications": retention in days and a limit in MB for the notifications shown in the history of a device (default 365 days, 10 MB); its own storage, so frequent entries of the panel log do not push the notifications out. Chapter "Logs": how much the logs keep, as a size in MB and a number of entries, once for messages and routines (default 30 MB, 5000 entries per message or routine) and once for the panel log (default 10 MB, 4000 entries). When a limit is reached, the oldest entries of all devices are dropped; a lower limit cuts at once and asks first. Chapter "Other data": the size of states and settings (no limit, they hardly grow)
- **Saving:** changes in the pop-up and in the settings apply only with "Save"; closing with unsaved changes asks "Discard changes?"

### Setup wizard

After a fresh installation a window opens once in the middle of the panel (as large as the settings; full screen on a phone) and leads through the basic settings. Nothing is applied until the last step, "Finish"; if you close in between, your step and choices are kept and the next start continues there. After "Finish" the learn page "Learn more" opens (see below).

- **Steps:** (a bar per step on top, each one a button to jump directly; forward only when the page is valid) Welcome, Integrations (switch off what you do not need), Device types, Devices (grouped by integration, expandable, one switch per group or device), Notifications (with an info mark behind each option that explains it in plain words, and a second, ring-shaped switch per integration and device for "Watch online status"), Labels (only if a device carries a Home Assistant label: pick a label and set monitoring, times, battery threshold and notifications for all its devices), Backup, quiet hours and system (only once a push target is chosen; the notification when a backup fails, the quiet hours plus the notification for high load of CPU, RAM and disk with the current value, limit and minimum duration) and a summary.
- **Notifications:** choose the push target (notify group or service), one switch per kind (failed devices with return, low battery, new devices, fully charged, updates) and, per row, the current values already filled in with the defaults and editable on the spot: "Notify after" (minutes), "Battery low below" (%), "Collect new devices" (minutes), "Full from" (%), the time of the update notification. An arrow on a row opens the integrations of that kind: switch some off for failed devices, low battery and new devices, or on for "Fully charged" (off by default, best practice). Failed devices, low battery and fully charged open once more down to the single devices, one switch each; under "Updates" the arrow lists the integrations with updates and, below, the single updates. In the settings the same choice per integration is a list above the single entries (tab Updates) and a tab "Updates" in the detail of every integration. A button sends a test message. Wrong values (out of range, "Notify after" shorter than the set "Failed after", which the wizard does not offer) block "Next" with a note.
- **Skip:** "Not now" closes the window and keeps your place ("Discard draft" on the welcome page starts over); "Don't show again" ends it for good. From step 1 on, the cross asks which of the two you want. Until the wizard has been finished once, the launcher shows a tile "Setup" at the top of the group "Device Panel" and an orange dot on the launcher button (not configurable, gone after "Finish" or "Don't show again").
- **Again later:** Settings › Panel › General › "Setup wizard" starts it again. The fields show the current state, nothing is reset. Closed without finishing, the tile and the dot come back. Administrators only; the state applies to the whole installation, existing installations count as finished (no window, no tile).

### Learn more

A learn page with short articles on offline devices (with pauses), battery warnings, system (load and services), backups, view and list, Magic Push, routines, dashboard cards and the app launcher, about two minutes each. The most important topics (outages, battery, system, backups, view) come first.

- **Layout:** nine tiles with a small sketch of the feature (an offline and a paused device, a battery with threshold, the load with services, a backup with preview, search and filter chips, a notification with push actions, a routine, the availability ring, the launcher). A tap opens the article: "What for?", the steps as a timeline, a "Good to know" note and the sketch larger with made-up example data (on the desktop to the right of the text, on a phone on top). A tab bar on top switches the topic (on a phone in three rows of three, scrolling away with the text there), "Back" and "Next" at the bottom lead through the topics, and the last one ends with "Done". The cross, Esc or a tap beside the window close it; on a phone the window is full screen.
- **After the wizard:** The page opens with "Setup complete" and a green tick on top, the tiles below. The wizard counts as finished with "Finish", even if you do not look at the topics or close the window right away.
- **Again later:** Settings › Panel › General, at the very bottom, right below the setup wizard: "Learn more" › "View topics". The settings stay open, also with unsaved changes.
- **Nothing stored:** The learn page has no setting and no state, so it is not part of the backup either.
- **In the browser:** the same page as an [interactive tour](https://diegofuego871.github.io/ha-device-panel/docs/tour/), without installing anything (German or English, light or dark). It shows made-up data only. It has one more article than the panel, a preview of the setup wizard (third place). The links `#bat`, `#rt` and so on open a single topic.

### Back up and restore

Under "Panel" › "General" (below "Start page", administrators only) all settings can be saved to one file and restored later, for example after a new installation or to move them to another Home Assistant.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/backup-restore.png" alt="Preview: what changes, what stays, what is skipped, with notes for missing push targets and devices" width="480"></p>

- **What goes in:** you choose the parts: notifications and monitoring, panel and display, settings per device, AI assessment and, off by default, routines, Magic Push and the personal settings of the users (view, app launcher, favourites, routine stars of every user; restored by user ID, unknown users are skipped, so the file then holds data of all users). The two update settings of the panel (pre-releases, automatic install) are part of "notifications and monitoring". No credentials and no tokens, with one exception: the ping URLs of the HealthCheck services are part of the part "Monitoring and notifications" (the URL of such a service is its key; keep the file private). "Copy" and "Paste text" are the way for the phone app, where saving a file does not always work.
- **Preview first:** nothing is written before "Apply". The preview counts what changes, stays the same or is not applied, per part, with examples.
- **What is missing is named:** unknown settings, values out of range, devices that do not exist here and routines or messages with a missing entity are skipped with the reason; a push target or integration that is gone is applied with a note.
- **Details:** the three tiles of the preview (will change, unchanged, not applied) and the section rows open a window with the full list: every change old → new (devices with their name), the unchanged values, and every skipped entry with its reason; unknown devices with name, ID and what they affect. "Copy report" puts the list on the clipboard. Routines and Magic Push messages show what they do (entity and action, or condition and push target), not only the name from the file.
- **Undo:** the state before is kept (and, on request, saved as a file); "Undo" brings it back exactly.

</details>

## AI assessment (optional)

Off by default. On a button press the panel asks an AI task of Home Assistant for a guess at the cause, based on facts about the device, its area, hub and similar devices. The function can only be switched on once an AI task is chosen in Home Assistant under "AI suggestions" (the settings link there). No keys, credentials or IDs are sent. AI tasks only exist in newer versions of Home Assistant (see "Good to know").

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/ai.png" alt="Device pop-up with the AI assessment" width="480"></p>

<details>
<summary><b>More about the AI assessment</b></summary>

- **Expert mode:** the prompt is adjustable, with groups of facts such as `{facts_area}` and `{facts_hub}`, and a preview shows the exact text
- **When it fails:** the pop-up shows the message of the AI task, and the log records the reason, so a quota, key or model problem can be found; an empty answer gets a second try, and a temporary overload of the provider (for example "503, high demand") is retried twice before an error is shown
- **Remove:** a button next to "Create again" takes the assessment away (pop-up and memory), a new one is one tap away
- **Follow-up questions:** under the assessment you can ask the AI more, with suggested questions as pills (the AI suggests them itself, to fit the device and its last answer) and a text field for your own; the answers appear as a conversation, at most three per assessment
- **Memory:** the last assessment of each device is kept and shown again when you open the device; the next assessment gets it, so the AI says what has changed. Long facts are trimmed to a fixed size.
- **Facts:** besides the device itself the AI sees the latest outages with time of day, the signal of the last 24 hours and 7 days, and for Bluetooth the receivers that heard the device (without addresses); it also knows whether a device is charged (robot vacuum, phone) or runs on batteries and talks about charging habits instead of battery life
- **Without AI:** the panel names the likely common cause of group outages and calculates the battery forecast by itself

</details>

## Entities for automations

The integration creates its own service device **"Device Panel"** with entities, so you can use the numbers in automations and dashboards. They are calculated every 30 seconds from the same list as the panel and only written to the history when they change.

<details>
<summary><b>The entities in detail</b></summary>

- **Sensors (counts):** devices active, hidden, offline, with warning, with battery, with low battery, charging, with weak reception, new (last 3 days) and with an update. Every sensor carries the names of the devices as attribute `names` (at most 20, `more` counts the rest). A warning is counted like in the panel (unstable, low battery, weak reception or no data; an outage counts as outage, not as warning). Disabled and unmonitored devices are not counted.
- **Availability:** the sensor **"Availability"** (percent of the devices online right now) with the numbers of the dashboard cards as attributes (average of 24 hours, stable, unstable, offline, without data, without online status, paused, warnings, outages, pulse of 24 hours, the longest outage and up to four offline devices). Pulse and list are not written to the history.
- **Binary sensors:** **Outage** (on when at least one device is offline) and **Problem** (on when there is an error in the log or a part of the integration is not running, see the status app).
- **Switches:** **Routines paused** (always; the same as "Pause all routines" in the panel, attribute `paused_until`) and, if you tick "As a switch and button in Home Assistant" in the assistant of a routine, one switch per routine that turns it on and off (attributes `next_run`, `last_run`, `last_result`, `failed`) and one button that runs it now (also while paused or when the routine is off); both are removed with the routine or when the option is switched off. Switches and buttons follow the permissions of Home Assistant: users without administrator rights can operate them too, while the panel itself is reserved for administrators. If you do not want that, hide or disable the entity
- **Error counter:** the sensor **"Errors (24 hours)"** counts the entries of level "error" in the panel log of the last 24 hours, with `last`, `last_category` and `last_at` as attributes (only the area and the time; title and text are in the panel, because attributes are visible to all users). What counts as an error (entries of level "error", warnings do not count): a routine that failed for good (after its retries, also when switching back or when run by hand), a push that could not be delivered (the sending failed, or the target is missing or invalid), a failed or unsupported live charging notification, and a failed restart of a part watched by the status app. The button **"Acknowledge errors"** sets the counter to zero: it remembers the moment of pressing (also across restarts), from then on only newer errors count. The log stays untouched, nothing is fixed or restarted, no notification is sent or withdrawn. **"Problem"** (binary sensor) is on while the counter is above zero or a part of the status app has a problem, so acknowledging can switch it off.
- Entities you do not need, you can disable in Home Assistant as usual. The own service device does not appear in the device list of the panel.

</details>

## Dashboard cards

The integration brings three cards for every Home Assistant dashboard. They appear in the dialog "Add card" (search "Device Panel") with a preview, nothing to set up:

- **Device Panel: Availability:** the ring with the share of devices online right now, the average of the last 24 hours and the lines stable, unstable, offline and without online status.
- **Device Panel: Offline right now:** how many devices are offline, the longest outage, up to four devices with their duration, the paused devices and the warnings.
- **Device Panel: Overview:** both together with the outage pulse of the last 24 hours.

The cards look like the tiles of the panel, follow the light or dark design of Home Assistant (and change with it) and read only the sensor **"Availability"** (state: percent online now; attributes with the numbers, the pulse and the offline devices). They need no administrator rights, so everyone who sees the dashboard sees the numbers. The outage pulse has the moving dot of the panel (it follows your setting "Animations" and the "reduce motion" of your system). Only administrators get the arrow, a tap on a tile opens the panel, and only they see the button "Pause" at each offline device: it opens the window of the panel and pauses through the service `device_panel.pause_monitoring` (an administrator service; fields `device_id`, `mode` = `online` or `date`, `until`), which you can also use in automations. In the editor you can choose the sensor; without a choice the card finds it itself.

<details>
<summary><b>The card is missing in "Add card"</b></summary>

The dialog knows only modules that were loaded together with the page. 1. Restart Home Assistant (reloading the integration is not enough). 2. Open `/device_panel/panel/card.js` in the browser: it must show source text. 3. Reload the browser hard (Ctrl+Shift+R); in the app: Settings › Troubleshooting › "Reset frontend cache", then close the app completely. 4. Paste the card as YAML (`type: custom:device-panel-card`): "Custom element doesn't exist" means the module was not loaded. 5. As a last resort add `/device_panel/panel/card.js` under Settings › Dashboards › Resources as JavaScript module.

</details>

## On the phone

The same panel as cards, with the same pop-ups, windows and assistants in full screen.

<p align="center"><img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/overview-mobile.png" alt="Phone: cards" width="250"> <img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/popup-mobile.png" alt="Phone: pop-up" width="250"> <img src="https://raw.githubusercontent.com/Diegofuego871/ha-device-panel/main/docs/screenshots/en/battery-mobile.png" alt="Phone: battery history" width="250"></p>

## Good to know

<details>
<summary><b>Good to know</b></summary>

- **How "offline" is detected:** a device is online as long as at least one of its entities that count as a sign of life is available; it is offline when all of them are `unavailable` (not `unknown`) for longer than "Offline after". A connectivity sensor (`binary_sensor`, device class `connectivity`) counts alone and takes precedence (`off` also means disconnected). Otherwise the enabled, visible entities without a category count (hidden and diagnostic ones only if nothing else exists). In the device pop-up, tab "Entities", the mark "Sign of life" shows which ones count. A tap on the mark excludes an entity (for example a template helper you attached yourself that is always available, so the device would never be offline); tap again to count it again. A chip row below the search field ("Sign of life", "Excluded", "Others", each with its number; a chip without entities is left out) filters the list as soon as at least one entity does not count as a sign of life; a tap on a chip filters, a second tap shows everything again. The choice applies after "Save", is part of the backup, and the last entity cannot be excluded: if all would be excluded, a note appears right away and "Save" opens a window saying it cannot be saved (otherwise there would be no status). The history shows for every outage and every return which entities counted as a sign of life and in which state (for example `sensor.x=unavailable`): in short form (at most 3 entities) always, in full with the ones you excluded when debug mode is switched on. A connectivity sensor that you do not want can be switched off with "Connectivity sensor counts" (global, per integration, per label, per device); the other entities then count, and at least one other entity must be left. Alternative: a template `binary_sensor` with device class `connectivity` on the device says directly whether the device is online.
- A device counts as offline after 2 minutes without a sign of life (adjustable, per integration, per label and per device).
- A signal counts as weak below -80 dBm or LQI 61. The warning threshold can be set per connection type, globally, per integration, per label and per device, or switched off.
- An outage lasts until Home Assistant sees the device online again, also across restarts. "At least" (≥) means the start is not known.
- The availability log covers 12 months by default (adjustable, 7 to 365 days) in its own file, not the recorder. Values deleted before the update (older than 31 days) cannot be filled in; the recorder only keeps ten days by default. Time while Home Assistant was not running counts as "no data".
- Hidden devices, integrations and device types are neither shown nor monitored. Every filter chip (area, integration, label and the others) can be hidden and reordered in the dialog "View".
- Battery warning from 1 to 50 % (default 15 %), per integration, per label and per device. An implausibly fast drop (for example 76 % to 2 % within minutes, a measurement error of some sensors) is held until a later report confirms it; fast-draining batteries such as a vacuum cleaner count at once. Nothing to set.
- Device type and connection type are detected automatically. You can fix either per integration or per label; a value set by hand on the device comes first. The type only applies in the panel, not in Home Assistant.
- Times and days follow your profile in Home Assistant: time format (12 or 24 hours) and time zone (that of the browser or that of Home Assistant). Routines and time windows always use the time zone of Home Assistant.
- On older versions of Home Assistant (from 2024.12) single features are missing: the AI assessment needs AI tasks (from 2025.7), and failed backups are only recognised by the sensors of the backup there.
- Signal history comes from the recorder or, for ZHA, Bluetooth, Thread and unrecorded sensors, from the panel itself.
- Bluetooth devices show the live signal of Bluetooth (best receiver), not the value of their own signal sensor. The path "Connected via" is recorded by the panel from the update on; earlier paths cannot be reconstructed.
- Every setting shows where it comes from: default, integration, label or device.
- Nothing security-relevant (tokens, keys) is ever shown in the panel. The one exception are the ping URLs of the HealthCheck services, which only administrators get to see.
- All screenshots in this manual show invented data.

</details>
