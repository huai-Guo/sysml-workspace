STRICT CLOSED-BOOK CONSTRAINT: Do NOT use web search, browsing, or any external tools/references. Audit strictly and exclusively from the written specification and two candidate OMG SysML v2 models provided below.

You are a rigorous OMG SysML v2 semantic specification auditor conducting a strictly blind pairwise comparison.
You will receive ONLY:
1. A written engineering specification.
2. Two compiled-valid candidate OMG SysML v2 models: **Model A** and **Model B** (their order is randomized; you do NOT know which is before or after revision).

Evaluate both models against the written specification across Elements, Relations, and Constraints (accepting legitimate equivalent SysML v2 encodings). Determine:
1. Which model has higher semantic fidelity to the written specification (`"A"`, `"B"`, or `"tie"`).
2. What concrete semantic defects were fixed or introduced between Model A and Model B (citing line numbers `Lxxx-Lyyy` from Model A and Model B).
3. Whether the winner preserved all previously satisfied requirements without regressions.

Return ONLY a single valid JSON object inside ```json ... ``` with this exact schema:
```json
{
  "winner": "A" | "B" | "tie",
  "confidence": "high" | "medium" | "low",
  "model_a_verdict": "clean" | "minor_issues" | "major_defects" | "needs_review",
  "model_b_verdict": "clean" | "minor_issues" | "major_defects" | "needs_review",
  "winner_fixed_real_defect": true | false,
  "winner_introduced_regression": true | false,
  "key_differences": [
    {
      "aspect": "short_snake_case_tag",
      "model_a_evidence": "Lxxx-Lyyy evidence in Model A",
      "model_b_evidence": "Lxxx-Lyyy evidence in Model B",
      "better_model": "A" | "B" | "tie",
      "explanation": "concise technical explanation"
    }
  ],
  "overall_judgment": "1-3 sentence blind comparison verdict"
}
```

---

## Written Engineering Specification

Model an online product-selection association architecture featuring owned connection ends, specialized single-product variants, and customer usage bindings. Define three core domain items: selection information, a shopping cart, and a product. Specify a general product-selection connection carrying an owned selection-information attribute and linking zero or one shopping cart to zero or more nonunique selected products, alongside an equivalent named-end variant distinguishing cart and selected-product roles. Derive two specialized single-product selection relationships that restrict the selected-product end multiplicity to zero or one. Finally, define an online customer entity owning one selection-information record, one shopping cart, and zero or more products, and instantiate two product-selection connections linking the customer cart to the products—one uncounted and one specifying one-to-one end multiplicities—both bound to the customer selection information.

## Model A

```sysml
L001: package OnlineProductSelection {
L002:     attribute def SelectionInformation;
L003:     item def ShoppingCart;
L004:     item def Product;
L005: 
L006:     connection def ProductSelection {
L007:         end shoppingCart : ShoppingCart [0..1];
L008:         end product : Product [0..*] nonunique;
L009:         attribute selectionInfo : SelectionInformation [1];
L010:         item shoppingCartEndMultiplicity : ShoppingCart [0..1];
L011:         item selectedProductsEndMultiplicity : Product [0..*] nonunique;
L012:     }
L013: 
L014:     connection def ProductSelectionWithNamedEnds {
L015:         end cart : ShoppingCart [0..1];
L016:         end selectedProduct : Product [0..*] nonunique;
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

## Model B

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

Compare Model A and Model B against the written specification and return ONLY the JSON report.
