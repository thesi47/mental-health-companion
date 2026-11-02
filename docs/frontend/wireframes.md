# Wireframes (FE-002, text version)

Replace or complement with photos/Figma exports in this folder. Every page: disclaimer on top, sidebar menu on the left.

## Home (`app.py`)
```
[logo]  | [Disclaimer: support tool, not a diagnosis ...........]
Sidebar | Mental Health Companion
 Home   | One-line welcome
 Chat   | > Chat            > Mood dashboard
 Mood.. | > Resources       > Model results
 Resou. |
 Model. |
```

## Chat (Sprint 1, grows through Sprint 4)
```
[Disclaimer]
Chat
[CRISIS BANNER, full width, only when is_crisis]        (S3)
 ---- history (user bubble / bot bubble) ----           (S4)
  You: ...
  Bot: reply text
       [Emotion card: emoji + label + confidence + bars]  (S1)
       [Risk badge: text "Moderate" + color + trend]      (S3)
       [Tip cards x N]  [Quick replies]                   (S4)
 [text box ............................] [Send]
 [Upload / record audio] [preview + waveform]            (S2)
```
States: loading spinner, friendly error box for `ServiceError`, empty state.

## Mood Dashboard (Sprint 5)
```
[Disclaimer]
Mood Dashboard        [Range: 7 / 30 / 90 days]
[Line chart: avg risk over dates]
[Bar chart: emotion counts]
[History table + emotion filter]
[Delete my data] -> confirm step
```

## Resources (Sprint 3)
```
[Disclaimer]
Resources
If you are in immediate danger: contact local emergency services.
[Helpline cards from config/helplines.json: name, number, hours]  (only verified numbers)
[Short coping tips]
```

## Model Results (Sprint 1)
```
[Disclaimer]
Model Results
[Table: model, accuracy, macro F1, dataset, date]   (docs/results/*.csv)
[Confusion matrix heatmap per model]
```
