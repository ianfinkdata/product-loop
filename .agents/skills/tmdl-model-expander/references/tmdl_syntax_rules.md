# TMDL Syntax & Formatting Rules

This reference document defines the strict formatting, indentation, and doc-comment rules for Power BI / Microsoft Fabric **Tabular Model Definition Language (TMDL)** files.

---

## 1. Doc-Comments (`/// `)

In TMDL, descriptions for tables, columns, and measures are declared using triple-slash doc-comments (`/// `) placed immediately above the object declaration:

### Table Descriptions
Placed at indentation level 0 (no leading tabs):
```tmdl
/// Main date dimension table supporting fiscal and calendar time intelligence.
table dim_calendar
	lineageTag: 65e5d105-d081-4382-887d-d4e29fb39f90
	dataCategory: Time
```

### Column Descriptions
Indented by exactly **1 tab** (`\t`), immediately above the `column` declaration:
```tmdl
	/// Primary key integer representation (YYYYMMDD) of the date.
	column datekey
		dataType: int64
		formatString: 0
		lineageTag: 790712de-ceb0-4d9f-8469-40b81a32b87a
		summarizeBy: none
		sourceColumn: datekey
```

### Measure Descriptions
Indented by exactly **1 tab** (`\t`), immediately above the `measure` declaration:
```tmdl
	/// Total unweighted pipeline value across opportunities in current context.
	measure 'total estimated deal value' = SUM(fact_opportunities[estimated_deal_value])
		formatString: \$#,0;(\$#,0);\$#,0
		lineageTag: 940d5fad-5287-4e03-ac79-7b659179f67a
```

---

## 2. Indentation Conventions

TMDL is strictly indentation-sensitive:
- **Base Level (0 tabs):** Top-level object declaration (`table <name>`, `relationship <id>`, `expression <name>`, `model Model`).
- **Level 1 (1 tab):** Properties of the table (`lineageTag:`, `dataCategory:`), column definitions (`column <name>`), measure definitions (`measure '<name>' = ...`), and partition definitions (`partition <name> = m`).
- **Level 2 (2 tabs):** Properties of columns or measures (`dataType:`, `formatString:`, `lineageTag:`, `summarizeBy:`, `sourceColumn:`, `annotation <name> = ...`).
- **Level 3+ (3 tabs):** M partition expressions (`let ... in ...`) or multiline DAX expressions.

---

## 3. Multiline Expressions & Backticks

When a DAX expression or indicator requires multiple lines, use triple backticks (`` ` ` ` ``):

```tmdl
	/// Value-weighted win rate computed as Won Value divided by Total Resolved Value.
	measure 'win rate by value' = ```
			
			VAR won_val = CALCULATE(SUM(fact_opportunities[estimated_deal_value]), dim_opportunity_status[status_code] IN {"CLOSED_WON", "ONBOARDED"})
			VAR resolved_val = CALCULATE(SUM(fact_opportunities[estimated_deal_value]), dim_opportunity_status[status_code] IN {"CLOSED_WON", "ONBOARDED", "CLOSED_LOST"})
			RETURN DIVIDE(won_val, resolved_val, 0)
			```
		formatString: 0.0%
		lineageTag: 0b8abe36-7971-453b-9993-2c90b12958a2
```

---

## 4. LineageTags (RFC 4122 UUIDs)

Every column and measure in TMDL requires a unique `lineageTag`.
- Format: Lowercase 8-4-4-4-12 hex string (e.g. `940d5fad-5287-4e03-ac79-7b659179f67a`).
- Always generate genuine UUID v4 identifiers when authoring new measures or columns.

---

## 5. Line Endings & Encoding

- **Encoding:** UTF-8 without BOM.
- **Line Endings:** Windows CRLF (`\r\n`) must be preserved across all checked-in PBIP and TMDL semantic models on Windows environments.
