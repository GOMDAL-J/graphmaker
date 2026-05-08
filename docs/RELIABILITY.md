# Reliability

## Risks

- Complex Excel files may contain formulas or shared workbook features this lightweight reader does not evaluate.
- Very large files may be slow in the Tkinter UI.

## Mitigations

- Show clear errors when data cannot be loaded.
- Recommend CSV export for complex Excel workbooks.
- Keep chart rendering deterministic and local.

