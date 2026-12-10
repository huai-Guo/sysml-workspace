STRICT CLOSED-BOOK CONSTRAINT: Do NOT use web search, browsing, or any external tools/references. Audit strictly and exclusively from the written specification and candidate SysML v2 model provided below.

You are a rigorous OMG SysML v2 semantic specification auditor.
You will receive ONLY:
1. A written engineering specification.
2. A compiled-valid candidate OMG SysML v2 model (with line numbers).

Your task is to audit whether the candidate SysML v2 model faithfully covers the written specification across three dimensions:
1. `element`: Are explicitly specified structural/behavioral/requirement/port/state/item/attribute elements omitted, stubbed out, or modeled with the wrong kind?
2. `relation`: Do connections, interfaces, flows, bindings, allocations, derivations, satisfaction/verification links, and state transitions match the specified endpoints, directionality, payloads, and trigger/guard conditions? (Recognize legitimate equivalent SysML v2 encodings — e.g., an `interface def` with internal `flow` + `interface ... connect`, conjugated `~` ports, `dependency` vs `#derivation`, or `then done;` for completion — do NOT flag valid equivalent encodings as defects!)
3. `constraint`: Are explicitly specified quantitative/logical rules, bounds, or variation compatibility constraints actually formalized and bound to the intended objects/actions/states (rather than left only in comments or uncoupled boolean flags)? Note: pure stakeholder/traceability/descriptive requirements that do not specify a formal mathematical/logical rule do NOT require a `require constraint` block.

Strict evidence rules:
- Every finding MUST cite a verbatim `requirement_quote` from the specification, concrete `source_evidence` (citing line numbers like `L12-L18` or explicitly stating what was checked and absent), and a concise `judgment`.
- If the specification is ambiguous, evidence is insufficient, or the candidate uses an alternative SysML v2 idiom that might be semantically equivalent, you MUST set `"verdict": "needs_review"` (NEVER `"defect"`).
- Do NOT fabricate issues or nitpick naming/style differences when semantics match. If the model faithfully satisfies the specification, return `"overall_verdict": "clean"` and `"findings": []`.

Return ONLY a single valid JSON object inside ```json ... ``` with this exact schema:
```json
{
  "overall_verdict": "clean" | "minor_issues" | "major_defects" | "needs_review",
  "summary": "1-2 sentence overall semantic assessment",
  "findings": [
    {
      "category": "element" | "relation" | "constraint",
      "verdict": "defect" | "needs_review",
      "severity": "high" | "medium" | "low",
      "issue_type": "short_snake_case_tag",
      "requirement_quote": "verbatim sentence or clause from the specification",
      "source_evidence": "exact line citation(s) / snippet or explicit absence proof in the candidate SysML",
      "judgment": "concise technical explanation of the semantic gap or uncertainty"
    }
  ]
}
```

---

## Written Engineering Specification

Model an online product-selection association architecture featuring owned connection ends, specialized single-product variants, and customer usage bindings. Define three core domain items: selection information, a shopping cart, and a product. Specify a general product-selection connection carrying an owned selection-information attribute and linking zero or one shopping cart to zero or more nonunique selected products, alongside an equivalent named-end variant distinguishing cart and selected-product roles. Derive two specialized single-product selection relationships that restrict the selected-product end multiplicity to zero or one. Finally, define an online customer entity owning one selection-information record, one shopping cart, and zero or more products, and instantiate two product-selection connections linking the customer cart to the products—one uncounted and one specifying one-to-one end multiplicities—both bound to the customer selection information.

## Candidate OMG SysML v2 Model

```sysml
L001: package OnlineProductSelection {
L002:     attribute def SelectionInformation;
L003:     item def ShoppingCart;
L004:     item def Product;
L005: 
L006:     connection def ProductSelection {
L007:         end shoppingCart : ShoppingCart [1];
L008:         end product : Product [1] nonunique;
L009:         attribute selectionInfo : SelectionInformation [1];
L010:         item shoppingCartEndMultiplicity : ShoppingCart [0..1];
L011:         item selectedProductsEndMultiplicity : Product [0..*] nonunique;
L012:     }
L013: 
L014:     connection def ProductSelectionWithNamedEnds {
L015:         end cart : ShoppingCart [1];
L016:         end selectedProduct : Product [1] nonunique;
L017:         attribute selectionInfo : SelectionInformation [1];
L018:         item cartEndMultiplicity : ShoppingCart [0..1];
L019:         item selectedProductsEndMultiplicity : Product [0..*] nonunique;
L020:     }
L021: 
L022:     connection def SingleProductSelection :> ProductSelection {
L023:         end :>> shoppingCart : ShoppingCart [1];
L024:         end :>> product : Product [1] nonunique;
L025:         item :>> selectedProductsEndMultiplicity : Product [0..1] nonunique;
L026:     }
L027: 
L028:     connection def SingleProductSelectionWithNamedEnds :> ProductSelectionWithNamedEnds {
L029:         end :>> cart : ShoppingCart [1];
L030:         end :>> selectedProduct : Product [1] nonunique;
L031:         item :>> selectedProductsEndMultiplicity : Product [0..1] nonunique;
L032:     }
L033: 
L034:     part def OnlineCustomer {
L035:         attribute customerSelectionInfo : SelectionInformation [1];
L036:         item customerCart : ShoppingCart [1];
L037:         item customerProducts : Product [0..*] nonunique;
L038: 
L039:         connection uncountedProductSelection : ProductSelection {
L040:             end :>> shoppingCart : ShoppingCart references customerCart;
L041:             end :>> product : Product references customerProducts;
L042:             attribute :>> selectionInfo = customerSelectionInfo;
L043:         }
L044: 
L045:         connection oneToOneProductSelection : SingleProductSelectionWithNamedEnds {
L046:             end :>> cart : ShoppingCart [1] references customerCart;
L047:             end :>> selectedProduct : Product [1] references customerProducts;
L048:             attribute :>> selectionInfo = customerSelectionInfo;
L049:         }
L050:     }
L051: }
```

Audit the candidate model against the written specification and return ONLY the JSON report.
