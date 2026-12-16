"""
B1 Written-Requirement Atomic Obligation Bank Builder & Validator (v2.0-draft).

Strictly derived from written requirement text ONLY:
  - Input: research/results/phase3_thesis_agent/two_track_review/evidence/requirement_items.csv
  - NEVER reads candidate SysML outputs, reference SysML models, or historical ratings.
  - Historical H3 scores are NOT backfilled.

Outputs (default: research/results/phase3_thesis_agent/b1_obligations_v2/):
  - obligations_v2.csv
  - obligations_v2_id_mapping.csv
  - OBLIGATIONS_V2_MANIFEST.json
  - OBLIGATIONS_V2_REVIEW_GUIDE.md
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
REQ_ITEMS_CSV = REPO_ROOT / "research/results/phase3_thesis_agent/two_track_review/evidence/requirement_items.csv"
DEFAULT_OUT = REPO_ROOT / "research/results/phase3_thesis_agent/b1_obligations_v2"
BANK_VERSION = "v2.0-draft"

VALID_DIMENSIONS = {"elements", "relations", "constraints", "behavior"}
VALID_NECESSITIES = {"required", "optional"}
VALID_CHANGE_TYPES = {"generation_new", "revise_add", "revise_preserve", "revise_revoke"}


def ob(
    req: str,
    orig: str,
    suffix: str,
    dim: str,
    claim: str,
    subj: str,
    pred: str,
    obj: str,
    quant: str,
    scope: str,
    equiv: str,
    unk: str,
    depends_on: str = "",
    necessity: str = "required",
    change_type: str = "generation_new",
) -> dict[str, str]:
    return {
        "requirement": req,
        "original_id": orig,
        "new_id": f"{req}:{orig}{suffix}",
        "dimension": dim,
        "source_sentence": "",  # populated verbatim from requirement_items.csv
        "atomic_claim": claim,
        "subject": subj,
        "predicate": pred,
        "object": obj,
        "quantifier_or_bound": quant,
        "scope": scope,
        "necessity": necessity,
        "task_change_type": change_type,
        "acceptable_equivalents": equiv,
        "unknown_conditions": unk,
        "depends_on": depends_on,
        "bank_version": BANK_VERSION,
    }


# Pure architectural/summary overview sentences from the 69-item bank whose substantive facts
# are decomposed completely under specific non-overlapping atomic obligations.
SUBSUMED_OVERVIEWS: dict[tuple[str, str], dict[str, str]] = {
    ("dev_src04_007", "OB_01"): {
        "covered_by": "OB_02a..OB_05k",
        "rationale": "High-level architectural summary; owned ends, single-product variants, and customer bindings are fully covered atomically under OB_02..OB_05.",
    },
    ("dev_src04_010", "OB_01"): {
        "covered_by": "OB_02a..OB_05d",
        "rationale": "High-level example summary; multi-causation and single-causation links across structural/behavioral elements are fully covered under OB_02..OB_05.",
    },
    ("dev_src04_011", "OB_01"): {
        "covered_by": "OB_02a..OB_07a",
        "rationale": "High-level domain summary of medical device causality chain; every structural/event/causal claim is covered under OB_02..OB_07.",
    },
    ("dev_src04_011", "OB_05"): {
        "covered_by": "OB_06a..OB_07a",
        "rationale": "Introductory framing ('two causal connections'); both concrete causal connections are specified atomically in OB_06 and OB_07.",
    },
    ("dev_src04_018", "OB_01"): {
        "covered_by": "OB_02a..OB_04h",
        "rationale": "High-level geometric assembly summary; 3D box/cylinder definitions, nested frames, and parametric bolt constraints are covered under OB_02..OB_04.",
    },
    ("dev_src04_059", "OB_01"): {
        "covered_by": "OB_02a..OB_06a",
        "rationale": "High-level temporal overview; concrete occurrence, individual, snapshot, and timeslice obligations are covered under OB_02..OB_06.",
    },
    ("dev_src04_076", "OB_01"): {
        "covered_by": "OB_02a..OB_06d",
        "rationale": "High-level structural decomposition overview; core types, baseline, and two variants are covered under OB_02..OB_06.",
    },
    ("dev_src04_083", "OB_01"): {
        "covered_by": "OB_02a..OB_07a",
        "rationale": "High-level behavioral workflow overview; operations, fork, branches, and termination semantics are covered under OB_02..OB_07.",
    },
    ("dev_src04_084", "OB_01"): {
        "covered_by": "OB_02a..OB_04c",
        "rationale": "High-level lifecycle termination overview; types, shutdown operation, and sequential terminations are covered under OB_02..OB_04.",
    },
    ("dev_src04_084", "OB_05"): {
        "covered_by": "OB_04a..OB_04c",
        "rationale": "Closing summary sentence restating OB_04's shutdown of referenced workflow process and hosting processor.",
    },
    ("dev_src05_092", "OB_01"): {
        "covered_by": "OB_02a..OB_07c",
        "rationale": "High-level lawnmower overview; assembly, engine subcomponents, attributes, force ports, and cutgrass sequence are covered under OB_02..OB_07.",
    },
}


def build_atomic_obligations() -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    add = items.append

    # =========================================================================
    # 1. dev_src04_007 (Online product-selection association architecture)
    # =========================================================================
    r = "dev_src04_007"
    add(ob(r, "OB_02", "a", "elements", "Define domain element for selection information.",
           "Package", "defines", "SelectionInformation", "1 definition", "package",
           "attribute def or item def SelectionInformation (validly typed where referenced)",
           "Ambiguous if only mentioned in comments without a formal definition."))
    add(ob(r, "OB_02", "b", "elements", "Define domain item for shopping cart.",
           "Package", "defines", "ShoppingCart", "1 item/part definition", "package",
           "item def ShoppingCart (or equivalent domain classifier if consistent with ends)",
           "Ambiguous if only unnamed inline usage exists."))
    add(ob(r, "OB_02", "c", "elements", "Define domain item for product.",
           "Package", "defines", "Product", "1 item/part definition", "package",
           "item def Product (or equivalent domain classifier if consistent with ends)",
           "Ambiguous if only unnamed inline usage exists."))

    add(ob(r, "OB_03", "a", "elements", "General product-selection connection carries an owned selection-information attribute.",
           "ProductSelection", "owns attribute", "SelectionInformation", "1 owned attribute", "ProductSelection",
           "attribute selectionInfo : SelectionInformation inside connection def (or item usage only if explicitly reconciled by expert as equivalent)",
           "Unknown if SelectionInformation is an item def causing kind-vs-type tension without clear SysML v2.0 attribute typing."))
    add(ob(r, "OB_03", "b", "relations", "General product-selection connection links zero or one shopping cart via an owned connection end.",
           "ProductSelection", "declares owned connection end", "ShoppingCart", "cross-multiplicity [0..1]", "ProductSelection",
           "end [0..1] item/part : ShoppingCart or named end with valid [0..1] cross-multiplicity",
           "Unknown if end-feature multiplicity vs cross-multiplicity semantics is disputed without compiler/expert ruling."))
    add(ob(r, "OB_03", "c", "relations", "General product-selection connection links zero or more nonunique selected products via an owned connection end.",
           "ProductSelection", "declares owned connection end", "Product", "cross-multiplicity [0..*] nonunique", "ProductSelection",
           "end [0..*] item/part : Product nonunique (or ordered nonunique if nonunique preserved)",
           "Unknown if multiplicity or nonunique keyword placement is syntactically ambiguous."))
    add(ob(r, "OB_03", "d", "elements", "Named-end product-selection variant owns selection-information attribute and distinguishes cart and selected-product end role names.",
           "NamedProductSelection", "defines named-end variant with roles", "cart, selectedProduct, selectionInfo", "1 variant with 2 named ends + 1 attribute", "package",
           "Separate connection def with explicit cart and selectedProduct role names and equivalent selectionInfo feature",
           "Unknown if only one connection definition exists and roles are partially named."))
    add(ob(r, "OB_03", "e", "relations", "Named-end product-selection variant preserves [0..1] cart end and [0..*] nonunique selected-product end multiplicities.",
           "NamedProductSelection", "preserves end multiplicities", "cart [0..1], selectedProduct [0..*] nonunique", "[0..1] and [0..*] nonunique", "NamedProductSelection",
           "Matching cross-multiplicities on named ends cart and selectedProduct",
           "Unknown if inherited without explicit redeclaration and base end multiplicities are ambiguous.",
           depends_on=f"{r}:OB_03d"))

    add(ob(r, "OB_04", "a", "relations", "First specialized single-product connection specializes the general connection and restricts the selected-product end to [0..1].",
           "SingleProductSelection", "specializes and restricts product end", "ProductSelection::product", "[0..1]", "package",
           "connection def SingleProductSelection :> ProductSelection redefining/restricting product end to [0..1]",
           "Unknown if positional end redefinition vs explicit :>> redefinition leaves target end ambiguous.",
           depends_on=f"{r}:OB_03c"))
    add(ob(r, "OB_04", "b", "relations", "Second specialized single-product connection specializes the named-end connection and restricts the selected-product end to [0..1].",
           "NamedSingleProductSelection", "specializes and restricts selectedProduct end", "NamedProductSelection::selectedProduct", "[0..1]", "package",
           "connection def NamedSingleProductSelection :> NamedProductSelection redefining selectedProduct end to [0..1]",
           "Unknown if positional end redefinition omits cart end or leaves selectedProduct multiplicity inherited as [0..*].",
           depends_on=f"{r}:OB_03e"))

    # OB_05a..OB_05k strictly following two_track_review/README.md exemplary decomposition
    add(ob(r, "OB_05", "a", "elements", "Online customer owns one selection-information record.",
           "OnlineCustomer", "owns", "SelectionInformation", "multiplicity [1] (default singleton)", "OnlineCustomer",
           "attribute or item usage typed by SelectionInformation owned by OnlineCustomer with effective multiplicity 1",
           "Unknown if referenced externally rather than owned, or multiplicity is left unconstrained [0..*]."))
    add(ob(r, "OB_05", "b", "elements", "Online customer owns one shopping cart.",
           "OnlineCustomer", "owns", "ShoppingCart", "multiplicity [1] (default singleton)", "OnlineCustomer",
           "item/part usage typed by ShoppingCart owned by OnlineCustomer with effective multiplicity 1",
           "Unknown if cart is ref-only without composition evidence."))
    add(ob(r, "OB_05", "c", "elements", "Online customer owns zero or more products.",
           "OnlineCustomer", "owns", "Product", "multiplicity [0..*]", "OnlineCustomer",
           "item/part usage typed by Product[0..*] (or [*]) owned by OnlineCustomer",
           "Unknown if multiplicity is omitted (defaulting to [1]) or ambiguous."))
    add(ob(r, "OB_05", "d", "elements", "Online customer scope instantiates two distinct product-selection connection usages.",
           "OnlineCustomer", "instantiates", "two ProductSelection connection usages", "2 distinct instances", "OnlineCustomer",
           "Two distinguishable connection/connect usages inside OnlineCustomer (not definitions only)",
           "Unknown if only one connection usage is declared or definitions are confused with usages."))
    add(ob(r, "OB_05", "e", "relations", "First customer connection instance links the customer's shopping cart to the customer's products.",
           "CustomerConnection_1", "connects", "customer.cart -> customer.products", "2 ends bound to customer's features", "OnlineCustomer",
           "connect statement or end bindings referencing customer's own cart and products",
           "Unknown if endpoints refer to types rather than customer-owned usages.",
           depends_on=f"{r}:OB_05d"))
    add(ob(r, "OB_05", "f", "relations", "Second customer connection instance links the customer's shopping cart to the customer's products.",
           "CustomerConnection_2", "connects", "customer.cart -> customer.products", "2 ends bound to customer's features", "OnlineCustomer",
           "connect statement or end bindings referencing customer's own cart and products",
           "Unknown if endpoints refer to types rather than customer-owned usages.",
           depends_on=f"{r}:OB_05d"))
    add(ob(r, "OB_05", "g", "relations", "First customer connection satisfies the 'uncounted' condition (no explicit usage-level end multiplicity override).",
           "CustomerConnection_1", "has multiplicity status", "uncounted (no explicit end multiplicity counts)", "uncounted", "OnlineCustomer",
           "Connection usage without explicit numeric end counts (relying on general ProductSelection definition)",
           "Unknown if 'uncounted' vs implicit default [1] in SysML v2.0 syntax is ambiguous and requires expert ruling.",
           depends_on=f"{r}:OB_05e"))
    add(ob(r, "OB_05", "h", "relations", "Second customer connection specifies [1] multiplicity on the shopping-cart end.",
           "CustomerConnection_2", "constrains cart end multiplicity", "cart end", "[1]", "OnlineCustomer",
           "Explicit [1] on cart end in connection usage or specialization to [1] cart end",
           "Unknown if end-feature multiplicity vs cross-multiplicity syntax causes dispute.",
           depends_on=f"{r}:OB_05f"))
    add(ob(r, "OB_05", "i", "relations", "Second customer connection specifies [1] multiplicity on the product end.",
           "CustomerConnection_2", "constrains product end multiplicity", "product end", "[1]", "OnlineCustomer",
           "Explicit [1] on product end in connection usage (e.g. connect [1] cart to [1] products or explicit end [1])",
           "Unknown if end-feature multiplicity vs cross-multiplicity syntax causes dispute.",
           depends_on=f"{r}:OB_05f"))
    add(ob(r, "OB_05", "j", "relations", "First customer connection binds its selection-information attribute to the customer's selection-information record.",
           "CustomerConnection_1", "binds selectionInfo to", "OnlineCustomer::selectionInfo", "1 binding", "OnlineCustomer",
           "redefinition `= customerSelectionInfo`, `bind` statement, or feature value inside connection body",
           "Unknown if bound to a type or unrelated variable instead of the customer's owned record.",
           depends_on=f"{r}:OB_05a|{r}:OB_05d"))
    add(ob(r, "OB_05", "k", "relations", "Second customer connection binds its selection-information attribute to the customer's selection-information record.",
           "CustomerConnection_2", "binds selectionInfo to", "OnlineCustomer::selectionInfo", "1 binding", "OnlineCustomer",
           "redefinition `= customerSelectionInfo`, `bind` statement, or feature value inside connection body",
           "Unknown if bound to a type or unrelated variable instead of the customer's owned record.",
           depends_on=f"{r}:OB_05a|{r}:OB_05d"))

    # =========================================================================
    # 2. dev_src04_010 (Cause-and-effect multi-causation & single-causation)
    # =========================================================================
    r = "dev_src04_010"
    add(ob(r, "OB_02", "a", "elements", "Define four component types representing two causal entities and two affected entities.",
           "Package", "defines part definitions", "2 causal component types + 2 affected component types", "4 part defs", "package",
           "Four distinct part defs (with or without shared base def)",
           "Unknown if fewer than 4 distinct types exist or roles cannot be distinguished."))
    add(ob(r, "OB_02", "b", "relations", "Define a four-way multi-causation connection linking two cause ends to two effect ends.",
           "MultiCausationConnection", "declares 4-way ends", "2 cause ends + 2 effect ends", "4 ends (2 cause, 2 effect)", "package",
           "connection def specializing CausationConnections::Multicausation (or domain multi-causation def) with 2 cause ends and 2 effect ends typed by the four component types",
           "Unknown if standard CausationConnections specialization is omitted and only generic 4-end connection is declared."))

    add(ob(r, "OB_03", "a", "elements", "Instantiate one part of each of the four component types.",
           "ModelScope", "instantiates", "1 part per each of the 4 component types", "4 part usages", "package_or_system",
           "Four typed part usages (singleton multiplicity) at package or enclosing system scope",
           "Unknown if usages are untyped or missing one of the four types.",
           depends_on=f"{r}:OB_02a"))
    add(ob(r, "OB_03", "b", "relations", "Bind the four part instances through a typed multi-causation connection.",
           "TypedMultiCausationUsage", "connects (typed)", "2 causal parts -> 2 affected parts", "1 typed 4-way connection usage", "package_or_system",
           "Typed connection usage (e.g. `connection : MultiCausation connect (c1, c2, e1, e2)` or valid named-end binding)",
           "Unknown if syntax is invalid or omits binding of all four endpoints.",
           depends_on=f"{r}:OB_02b|{r}:OB_03a"))
    add(ob(r, "OB_03", "c", "relations", "Bind the four part instances through an untyped multi-causation connection.",
           "UntypedMultiCausationUsage", "connects (untyped)", "2 causal parts -> 2 affected parts", "1 untyped 4-way connection usage", "package_or_system",
           "Untyped `connection connect (c1, c2, e1, e2)` or `connect (c1, c2, e1, e2)` binding all 4 parts",
           "Unknown if syntax is invalid or connection is typed when untyped was required.",
           depends_on=f"{r}:OB_03a"))

    add(ob(r, "OB_04", "a", "elements", "Declare an occurrence, an item, a part, and an operational action.",
           "ModelScope", "declares four heterogeneous usages", "occurrence, item, part, action", "4 usages (1 of each kind)", "package_or_system",
           "Formal `occurrence`, `item`, `part`, and `action` usages (typed or untyped)",
           "Unknown if any of the four modeling kinds is substituted by a different kind (e.g. part instead of action)."))
    add(ob(r, "OB_04", "b", "relations", "Connect the occurrence, item, part, and action using an inline multi-causation connection.",
           "InlineMultiCausation", "connects inline", "(occurrence, item) -> (part, action)", "1 inline multi-causation connection", "package_or_system",
           "Inline multi-causation / connection usage directly connecting all four elements",
           "Unknown if cause/effect roles or all four participants cannot be verified.",
           depends_on=f"{r}:OB_04a"))
    add(ob(r, "OB_04", "c", "relations", "Connect the occurrence and item as causes to the part and action as effects using named cause-and-effect role references.",
           "NamedRoleMultiCausation", "connects with named cause/effect roles", "causes={occurrence, item}, effects={part, action}", "1 named-role multi-causation connection", "package_or_system",
           "Connection usage explicitly referencing cause roles for occurrence & item and effect roles for part & action",
           "Unknown if cause/effect direction is reversed or role references are omitted.",
           depends_on=f"{r}:OB_04a"))

    add(ob(r, "OB_05", "a", "relations", "Establish a direct pairwise causation link from the occurrence to the part.",
           "PairwiseCausation_1", "causally links", "occurrence -> part", "1 directed pairwise link", "package_or_system",
           "Direct causation connection (e.g. `connection : Causation connect occurrence to part` or domain single-causation link)",
           "Unknown if direction is reversed or link connects wrong endpoints.",
           depends_on=f"{r}:OB_04a"))
    add(ob(r, "OB_05", "b", "relations", "Establish a direct pairwise causation link from the item to the action.",
           "PairwiseCausation_2", "causally links", "item -> action", "1 directed pairwise link", "package_or_system",
           "Direct causation connection from item to action",
           "Unknown if direction is reversed or endpoints mismatch.",
           depends_on=f"{r}:OB_04a"))
    add(ob(r, "OB_05", "c", "constraints", "Annotate the item-to-action causation link with causation metadata specifying necessity as true.",
           "PairwiseCausation_2", "is annotated with metadata", "necessity = true", "Boolean true", "PairwiseCausation_2",
           "`@CausationMetadata { isNecessary = true; ... }` or equivalent formal metadata usage with necessity = true",
           "Unknown if necessity is only stated in a doc comment rather than formal metadata.",
           depends_on=f"{r}:OB_05b"))
    add(ob(r, "OB_05", "d", "constraints", "Annotate the item-to-action causation link with causation metadata specifying probability as 0.1.",
           "PairwiseCausation_2", "is annotated with metadata", "probability = 0.1", "Real 0.1", "PairwiseCausation_2",
           "`@CausationMetadata { probability = 0.1; ... }` or equivalent formal metadata usage with probability = 0.1",
           "Unknown if probability is only stated in prose comment rather than formal metadata.",
           depends_on=f"{r}:OB_05b"))

    # =========================================================================
    # 3. dev_src04_011 (Medical device failure causality chain)
    # =========================================================================
    r = "dev_src04_011"
    add(ob(r, "OB_02", "a", "elements", "Represent a medical device assembly containing an internal battery component.",
           "MedicalDevice", "contains (composition)", "battery", "1 internal battery part", "MedicalDevice",
           "part def / part MedicalDevice owning composite `part battery` (not ref)",
           "Unknown if battery is modeled as external ref rather than internal component."))
    add(ob(r, "OB_02", "b", "relations", "Medical device assembly references an external patient entity.",
           "MedicalDevice", "references (non-composite)", "patient", "1 external reference", "MedicalDevice",
           "`ref part patient : Patient` inside MedicalDevice (or explicit external association preserving non-containment)",
           "Unknown if patient is modeled as a composite owned part inside the medical device."))

    add(ob(r, "OB_03", "a", "behavior", "Define battery-depletion failure event occurrence within the battery component.",
           "Battery", "owns event occurrence", "batteryDepletion", "1 event occurrence", "Battery",
           "`event occurrence` or `occurrence` representing battery depletion inside Battery",
           "Unknown if declared outside Battery or only as a boolean attribute/comment.",
           depends_on=f"{r}:OB_02a"))
    add(ob(r, "OB_03", "b", "behavior", "Define inability-to-be-charged failure event occurrence within the battery component.",
           "Battery", "owns event occurrence", "batteryCannotBeCharged", "1 event occurrence", "Battery",
           "`event occurrence` or `occurrence` representing inability to be charged inside Battery",
           "Unknown if declared outside Battery or merged into a single undifferentiated fault event.",
           depends_on=f"{r}:OB_02a"))

    add(ob(r, "OB_04", "a", "behavior", "Define a device-failure event occurrence at the medical device level.",
           "MedicalDevice", "owns event occurrence", "deviceFailure", "1 event occurrence", "MedicalDevice",
           "`event occurrence` or `occurrence` representing device failure owned by MedicalDevice",
           "Unknown if nested inside battery or omitted.",
           depends_on=f"{r}:OB_02a"))
    add(ob(r, "OB_04", "b", "behavior", "Define a therapy-delayed event occurrence within the referenced patient entity.",
           "Patient", "owns event occurrence", "therapyDelayed", "1 event occurrence", "Patient",
           "`event occurrence` or `occurrence` representing therapy delayed owned by Patient",
           "Unknown if owned by MedicalDevice instead of Patient.",
           depends_on=f"{r}:OB_02b"))

    add(ob(r, "OB_06", "a", "relations", "Establish a multi-causation relationship where both battery depletion and cannot-be-charged events jointly cause device failure.",
           "BatteryToDeviceMultiCausation", "causally connects (multi-causation)", "(battery.depletion, battery.cannotBeCharged) -> deviceFailure", "2 joint causes -> 1 effect", "MedicalDevice_or_context",
           "Multi-causation connection (e.g. `#multicausation` / `Multicausation` / 3-end causal connection) binding both battery events as causes and deviceFailure as effect",
           "Unknown if replaced by two independent single-causation links without joint multi-causation semantics.",
           depends_on=f"{r}:OB_03a|{r}:OB_03b|{r}:OB_04a"))

    add(ob(r, "OB_07", "a", "relations", "Define a direct causation link from the device-failure event to the patient therapy-delayed event.",
           "DeviceToPatientCausation", "causally connects (direct)", "deviceFailure -> patient.therapyDelayed", "1 cause -> 1 effect", "MedicalDevice_or_context",
           "Direct causation connection (`#causation` / `Causation` / directed causal link) from deviceFailure to patient.therapyDelayed",
           "Unknown if direction is reversed or link connects parts instead of the failure/therapy-delayed events.",
           depends_on=f"{r}:OB_04a|{r}:OB_04b"))

    # =========================================================================
    # 4. dev_src04_018 (3D vehicle geometric assembly & bolt-pattern constraints)
    # =========================================================================
    r = "dev_src04_018"
    add(ob(r, "OB_02", "a", "constraints", "Define chassis as a box with dimensions 4800 x 1840 x 1350 mm.",
           "Chassis", "has box geometry", "length=4800 mm, width=1840 mm, height=1350 mm", "4800, 1840, 1350 mm", "Chassis",
           "Box/Cuboid shape specialization or attributes binding 4800, 1840, 1350 with mm (or equivalent 4.8, 1.84, 1.35 m)",
           "Unknown if units are omitted or mixed inconsistently without conversion."))
    add(ob(r, "OB_02", "b", "constraints", "Define lug bolt as a cylinder with 14 mm radius and 40 mm height.",
           "LugBolt", "has cylinder geometry", "radius=14 mm, height=40 mm", "r=14 mm, h=40 mm", "LugBolt",
           "Cylinder shape specialization or attributes binding radius=14 mm (or diameter=28 mm) and height=40 mm",
           "Unknown if radius vs diameter is ambiguous or units omitted."))
    add(ob(r, "OB_02", "c", "constraints", "Define wheel as a cylinder with 220 mm width.",
           "Wheel", "has cylinder width/height", "width=220 mm", "220 mm", "Wheel",
           "Cylinder height/width attribute bound to 220 mm",
           "Unknown if units omitted or conflicting dimension assigned."))
    add(ob(r, "OB_02", "d", "constraints", "Define wheel radius as half of 22 inches plus 110 mm of tire height.",
           "Wheel", "defines parametric radius", "(22 in / 2) + 110 mm", "11 in + 110 mm (389.4 mm)", "Wheel",
           "Symbolic expression `(22 [in] / 2) + 110 [mm]` (or `11 * 25.4 + 110` mm with valid unit consistency)",
           "Unknown if raw incompatible numbers like `(22/2)*inch + 110` mix units without conversion."))

    add(ob(r, "OB_03", "a", "relations", "Equip each wheel with 1 to 5 lug bolts.",
           "Wheel", "owns", "LugBolt", "multiplicity [1..5]", "Wheel",
           "`part lugBolts : LugBolt[1..5]` (or explicit ordered [1..5] lug bolt collection)",
           "Unknown if fixed to [5] only instead of [1..5], or unconstrained [0..*].",
           depends_on=f"{r}:OB_02b|{r}:OB_02c"))
    add(ob(r, "OB_03", "b", "constraints", "Constrain lug bolts evenly over 360 degrees at 72-degree angular intervals.",
           "Wheel", "enforces angular bolt-pattern constraint", "72 deg spacing over 360 deg", "72 deg / 360 deg", "Wheel",
           "Asserted constraint or per-bolt frame rotation binding angle = i * 72 deg (or 360/5 deg)",
           "Unknown if constraint is declared as non-asserted passive usage or only in comments.",
           depends_on=f"{r}:OB_03a"))
    add(ob(r, "OB_03", "c", "constraints", "Constrain lug bolts along a 60 mm placement circle radius.",
           "Wheel", "enforces radial bolt-pattern constraint", "placement circle radius = 60 mm", "60 mm", "Wheel",
           "Asserted constraint or parametric polar/Cartesian translation placing each bolt at radial distance 60 mm",
           "Unknown if non-asserted or radius vs diameter (60 mm vs 30 mm) is contradictory.",
           depends_on=f"{r}:OB_03a"))
    add(ob(r, "OB_03", "d", "constraints", "Constrain lug bolts at -8 mm axial offset.",
           "Wheel", "enforces axial bolt-pattern offset", "axial offset = -8 mm", "-8 mm", "Wheel",
           "Asserted constraint or frame translation placing bolts at axial coordinate -8 mm",
           "Unknown if sign (+8 vs -8) or axis correspondence is unspecified.",
           depends_on=f"{r}:OB_03a"))

    add(ob(r, "OB_04", "a", "elements", "Instantiate a vehicle with a millimeter coordinate datum at the chassis bottom center (+X forward, +Z upward).",
           "Vehicle", "defines coordinate datum", "mm datum (+X forward, +Z upward)", "1 datum frame, unit mm", "Vehicle",
           "CoordinateFrame / datum in mm with documented or explicit +X forward, +Z upward orientation",
           "Unknown if coordinate frame or mm unit is omitted."))
    add(ob(r, "OB_04", "b", "constraints", "Center the chassis relative to the vehicle datum via negative half-length (-2400 mm) and negative half-width (-920 mm) translation.",
           "Vehicle::chassis", "is translated by", "(-length/2, -width/2, 0)", "(-2400, -920, 0) mm", "Vehicle",
           "Translation vector `(-chassis.length/2, -chassis.width/2, 0)` or `(-2400, -920, 0)` mm relative to vehicle datum",
           "Unknown if signs are positive or translation is omitted/unasserted.",
           depends_on=f"{r}:OB_02a|{r}:OB_04a"))
    add(ob(r, "OB_04", "c", "elements", "Mount four distinct wheels on the vehicle (front-left, front-right, rear-left, rear-right).",
           "Vehicle", "owns", "4 Wheel usages", "4 wheels", "Vehicle",
           "Four named wheel usages or indexed wheel[4] with distinct mounting frames",
           "Unknown if fewer than 4 wheels or identical unpositioned instances.",
           depends_on=f"{r}:OB_02c"))
    add(ob(r, "OB_04", "d", "constraints", "Position front wheels at x = 1670 mm.",
           "Vehicle::frontWheels", "have longitudinal X position", "x = 1670 mm", "1670 mm", "Vehicle",
           "Translation X coordinate +1670 mm for both front wheels",
           "Unknown if front/rear swapped or value unasserted.",
           depends_on=f"{r}:OB_04c"))
    add(ob(r, "OB_04", "e", "constraints", "Position rear wheels at x = -1820 mm.",
           "Vehicle::rearWheels", "have longitudinal X position", "x = -1820 mm", "-1820 mm", "Vehicle",
           "Translation X coordinate -1820 mm for both rear wheels",
           "Unknown if sign inverted or value unasserted.",
           depends_on=f"{r}:OB_04c"))
    add(ob(r, "OB_04", "f", "constraints", "Position left/right wheels symmetrically at y = ±720 mm.",
           "Vehicle::wheels", "have lateral Y positions", "y = +720 mm and y = -720 mm", "±720 mm", "Vehicle",
           "Symmetric +720 mm and -720 mm Y translation for left/right pairs",
           "Unknown if both sides use same sign or Y offset omitted.",
           depends_on=f"{r}:OB_04c"))
    add(ob(r, "OB_04", "g", "constraints", "Position all four wheels at vertical height z = 80 mm.",
           "Vehicle::wheels", "have vertical Z position", "z = 80 mm", "80 mm", "Vehicle",
           "Z translation = 80 mm for all four wheels",
           "Unknown if z differs across wheels or omitted.",
           depends_on=f"{r}:OB_04c"))
    add(ob(r, "OB_04", "h", "constraints", "Orient all four wheels via 90-degree X-axis rotations.",
           "Vehicle::wheels", "have orientation rotation", "90 deg about X-axis", "90 deg (pi/2 rad) around X", "Vehicle",
           "Rotation transformation of 90 deg (or ±90 deg where wheel axis symmetry applies) about X-axis on each wheel frame",
           "Unknown if rotation axis is unspecified or rotation omitted.",
           depends_on=f"{r}:OB_04c"))

    # =========================================================================
    # 5. dev_src04_035 (HSUVRequirements hierarchy)
    # =========================================================================
    r = "dev_src04_035"
    add(ob(r, "OB_01", "a", "elements", "Define the requirements hierarchy package named HSUVRequirements.",
           "Model", "declares package", "HSUVRequirements", "1 package", "root",
           "`package HSUVRequirements`",
           "Unknown if package is differently named without clear equivalence."))
    add(ob(r, "OB_01", "b", "relations", "Ground requirement definitions in standard requirement check types.",
           "HSUVRequirements", "specializes standard requirement types", "Requirements::RequirementCheck (or standard requirement def)", "standard grounding", "HSUVRequirements",
           "Specializing `Requirements::RequirementCheck` or using native SysML v2 `requirement def` (which implicitly specializes `RequirementCheck`)",
           "Unknown if custom unrelated non-requirement definitions are used."))

    add(ob(r, "OB_02", "a", "elements", "Define functional requirement UR1.1 Load.",
           "HSUVRequirements", "defines functional requirement", "UR1.1 Load", "1 requirement def/usage", "HSUVRequirements",
           "Requirement def/usage with short name `<'UR1.1'>` and name `Load` typed/categorized as functional requirement",
           "Unknown if ID/name or functional classification is omitted."))
    add(ob(r, "OB_02", "b", "elements", "UR1.1 Load contains three composite sub-requirements: Passengers, FuelCapacity, and Cargo.",
           "UR1.1 Load", "composes sub-requirements", "Passengers, FuelCapacity, Cargo", "3 composite sub-requirements", "Load",
           "Three composite (owned, non-ref) requirement usages/defs for Passengers, FuelCapacity, and Cargo inside Load",
           "Unknown if modeled as `ref` rather than composite ownership, or any of the three is missing.",
           depends_on=f"{r}:OB_02a"))

    add(ob(r, "OB_03", "a", "elements", "Define performance requirement UR1.2 EcoFriendliness.",
           "HSUVRequirements", "defines performance requirement", "UR1.2 EcoFriendliness", "1 requirement", "HSUVRequirements",
           "Requirement with short name `<'UR1.2'>` and name `EcoFriendliness` typed/categorized as performance requirement",
           "Unknown if ID/name or performance classification is omitted."))
    add(ob(r, "OB_03", "b", "elements", "UR1.2 EcoFriendliness contains sub-requirement URI1.2.1 Emissions.",
           "UR1.2 EcoFriendliness", "contains sub-requirement", "URI1.2.1 Emissions", "1 sub-requirement", "EcoFriendliness",
           "Nested requirement with short name `<'URI1.2.1'>` (or `<'UR1.2.1'>` noted as typo variant if documented) and name `Emissions`",
           "Unknown if placed outside EcoFriendliness.",
           depends_on=f"{r}:OB_03a"))
    add(ob(r, "OB_03", "c", "constraints", "Emissions sub-requirement specifies meeting 2010 Kyoto Accord emissions standards as a regulatory limit.",
           "URI1.2.1 Emissions", "specifies regulatory limit", "2010 Kyoto Accord emissions standards", "regulatory category + Kyoto 2010 specification", "Emissions",
           "Regulatory requirement typing/categorization plus doc/text or formal constraint referencing 2010 Kyoto Accord standards",
           "Unknown if regulatory nature is missing or Kyoto Accord 2010 stipulation is omitted.",
           depends_on=f"{r}:OB_03b"))

    add(ob(r, "OB_04", "a", "elements", "Define performance requirement UR1.3 Performance.",
           "HSUVRequirements", "defines performance requirement", "UR1.3 Performance", "1 requirement", "HSUVRequirements",
           "Requirement with short name `<'UR1.3'>` and name `Performance` typed/categorized as performance requirement",
           "Unknown if ID/name or performance classification is omitted."))
    add(ob(r, "OB_04", "b", "elements", "UR1.3 Performance decomposes into Acceleration, Braking, Range, Power, and UR1.3.1 FuelEconomy.",
           "UR1.3 Performance", "decomposes into sub-requirements", "Acceleration, Braking, Range, Power, UR1.3.1 FuelEconomy", "5 sub-requirements", "Performance",
           "Five nested sub-requirements inside Performance including `<'UR1.3.1'> FuelEconomy`",
           "Unknown if any of the five sub-requirements is missing or not owned by Performance.",
           depends_on=f"{r}:OB_04a"))
    add(ob(r, "OB_04", "c", "constraints", "UR1.3.1 FuelEconomy stipulates fuel economy exceeding the 95th percentile of cars built in 2004.",
           "UR1.3.1 FuelEconomy", "stipulates threshold", "fuel economy > 95% of 2004 cars", "> 95% (2004 baseline)", "FuelEconomy",
           "Doc/text and/or formal `require constraint` capturing strict `>` over the 95% threshold of 2004 cars",
           "Unknown if threshold 95% or 2004 baseline is omitted or weakened to `>=` without justification.",
           depends_on=f"{r}:OB_04b"))

    add(ob(r, "OB_05", "a", "elements", "Define requirement UR1.4 Ergonomics.",
           "HSUVRequirements", "defines requirement", "UR1.4 Ergonomics", "1 requirement", "HSUVRequirements",
           "Requirement def/usage with short name `<'UR1.4'>` and name `Ergonomics`",
           "Unknown if omitted or unnamed."))

    add(ob(r, "OB_06", "a", "elements", "Establish top-level requirement group named HybridSUVSpec.",
           "HSUVRequirements", "defines requirement group", "HybridSUVSpec", "1 requirement group/usage", "HSUVRequirements",
           "`requirement HybridSUVSpec` or `requirement def HybridSUVSpec`",
           "Unknown if omitted."))
    add(ob(r, "OB_06", "b", "relations", "HybridSUVSpec mandates Load, EcoFriendliness, Performance, and Ergonomics by reference via formal require semantics.",
           "HybridSUVSpec", "mandates by reference", "Load, EcoFriendliness, Performance, Ergonomics", "4 referenced required requirements", "HybridSUVSpec",
           "`require Load; require EcoFriendliness; require Performance; require Ergonomics;` (or typed `require` usages referencing the 4 definitions/usages, not plain non-required declarations)",
           "Unknown if listed as plain nested `requirement` without `require` mandate or as fresh duplicates instead of references.",
           depends_on=f"{r}:OB_02a|{r}:OB_03a|{r}:OB_04a|{r}:OB_05a|{r}:OB_06a"))

    # =========================================================================
    # 6. dev_src04_059 (Temporal occurrence, snapshot & timeslice structures)
    # =========================================================================
    r = "dev_src04_059"
    add(ob(r, "OB_02", "a", "elements", "Define general occurrence type Occ containing attribute a.",
           "Occ", "declares attribute", "attribute a", "1 occurrence def + 1 attribute", "Occ",
           "`occurrence def Occ { attribute a; ... }`",
           "Unknown if Occ is not an occurrence def or attribute a is missing."))
    add(ob(r, "OB_02", "b", "relations", "Occ references an external occurrence occ1 of type Occ.",
           "Occ", "references occurrence", "ref occurrence occ1 : Occ", "1 referenced occurrence", "Occ",
           "`ref occurrence occ1 : Occ;` inside Occ",
           "Unknown if modeled as owned composite occurrence rather than ref.",
           depends_on=f"{r}:OB_02a"))
    add(ob(r, "OB_02", "c", "elements", "Occ owns a composite occurrence occ2 of type Occ.",
           "Occ", "owns occurrence", "occurrence occ2 : Occ", "1 owned occurrence", "Occ",
           "`occurrence occ2 : Occ;` (composite, non-ref) inside Occ",
           "Unknown if modeled as `ref` rather than owned.",
           depends_on=f"{r}:OB_02a"))
    add(ob(r, "OB_02", "d", "elements", "Occ contains item x and part y.",
           "Occ", "contains", "item x, part y", "1 item + 1 part", "Occ",
           "`item x;` and `part y;` inside Occ",
           "Unknown if item/part kinds are swapped or omitted.",
           depends_on=f"{r}:OB_02a"))
    add(ob(r, "OB_02", "e", "behavior", "Occ contains an individual snapshot s of type Ind.",
           "Occ", "contains temporal snapshot", "individual snapshot s : Ind", "1 individual snapshot", "Occ",
           "`individual snapshot s : Ind;` (or `snapshot individual s : Ind`) using formal snapshot keyword",
           "Unknown if modeled as ordinary occurrence without `snapshot` semantics.",
           depends_on=f"{r}:OB_02a|{r}:OB_04a"))
    add(ob(r, "OB_02", "f", "behavior", "Occ contains a timeslice t.",
           "Occ", "contains temporal timeslice", "timeslice t", "1 timeslice", "Occ",
           "`timeslice t;` using formal SysML v2 timeslice keyword",
           "Unknown if modeled as ordinary occurrence without `timeslice` semantics.",
           depends_on=f"{r}:OB_02a"))

    add(ob(r, "OB_03", "a", "elements", "Instance occ : Occ includes owned occurrence o1 : Occ, referenced occurrence o2 : Occ, and item z.",
           "occ", "instantiates Occ and contains", "owned occurrence o1 : Occ, ref occurrence o2 : Occ, item z", "1 instance + 3 nested features", "package",
           "`occurrence occ : Occ { occurrence o1 : Occ; ref occurrence o2 : Occ; item z; }`",
           "Unknown if owned vs ref distinction on o1/o2 is inverted or occ is untyped.",
           depends_on=f"{r}:OB_02a"))

    add(ob(r, "OB_04", "a", "behavior", "Define individual occurrence type Ind encapsulating snapshot s2.",
           "Ind", "defines individual occurrence def with snapshot", "snapshot s2", "1 individual def + 1 snapshot", "package",
           "`individual occurrence def Ind { snapshot s2; ... }`",
           "Unknown if `individual` or `snapshot` keywords are omitted."))
    add(ob(r, "OB_04", "b", "behavior", "Individual occurrence type Ind encapsulates timeslice t2.",
           "Ind", "contains temporal timeslice", "timeslice t2", "1 timeslice", "Ind",
           "`timeslice t2;` inside Ind",
           "Unknown if `timeslice` keyword is omitted.",
           depends_on=f"{r}:OB_04a"))

    add(ob(r, "OB_05", "a", "relations", "Declare individual instance ind conforming to both Ind and Occ.",
           "ind", "is typed by both", "Ind, Occ", "1 individual usage with 2 types", "package",
           "`individual occurrence ind : Ind, Occ` (or `individual ind : Ind, Occ`)",
           "Unknown if typed by only one of Ind/Occ or missing `individual`.",
           depends_on=f"{r}:OB_02a|{r}:OB_04a"))
    add(ob(r, "OB_05", "b", "behavior", "ind incorporates snapshot s3.",
           "ind", "contains temporal snapshot", "snapshot s3", "1 snapshot", "ind",
           "`snapshot s3;` inside ind",
           "Unknown if `snapshot` keyword is omitted.",
           depends_on=f"{r}:OB_05a"))
    add(ob(r, "OB_05", "c", "behavior", "ind incorporates individual timeslice t3 derived from ind itself.",
           "ind", "contains self-derived individual timeslice", "individual timeslice t3 :> ind", "1 individual timeslice subsetting ind", "ind",
           "`individual timeslice t3 :> ind;` (or typed/subsetting ind)",
           "Unknown if t3 does not derive/subset from ind or omits `individual`/`timeslice`.",
           depends_on=f"{r}:OB_05a"))
    add(ob(r, "OB_05", "d", "behavior", "ind incorporates individual snapshot s4 of type Ind.",
           "ind", "contains typed individual snapshot", "individual snapshot s4 : Ind", "1 individual snapshot typed by Ind", "ind",
           "`individual snapshot s4 : Ind;` inside ind",
           "Unknown if `individual`, `snapshot`, or `: Ind` typing is dropped.",
           depends_on=f"{r}:OB_05a"))

    add(ob(r, "OB_06", "a", "elements", "Declare an untyped occurrence o1 nesting a child occurrence o2.",
           "Package", "declares nested untyped occurrence", "occurrence o1 { occurrence o2; }", "1 parent + 1 child occurrence", "package",
           "`occurrence o1 { occurrence o2; }` (distinct from occ::o1, untyped)",
           "Unknown if o1 is typed by Occ/Ind or o2 is not nested inside o1."))

    # =========================================================================
    # 7. dev_src04_065 (Structured control-flow action: if/while/loop/for)
    # =========================================================================
    r = "dev_src04_065"
    add(ob(r, "OB_01", "a", "behavior", "Define a structured control-flow action.",
           "Package", "defines", "structured control-flow action", "1 action def/usage", "package",
           "`action` or `action def` hosting the control-flow steps",
           "Unknown if modeled solely as state machine or prose without action control flow."))
    add(ob(r, "OB_01", "b", "elements", "Control-flow action owns integer attribute i initialized to 0.",
           "ControlFlowAction", "owns initialized attribute", "i : Integer = 0 (or := 0)", "1 Integer attribute, initial value 0", "ControlFlowAction",
           "`attribute i : Integer := 0;` or `var attribute i : Integer = 0;`",
           "Unknown if initial value 0 is missing or type is not Integer.",
           depends_on=f"{r}:OB_01a"))
    add(ob(r, "OB_01", "c", "elements", "Control-flow action owns boolean attribute b.",
           "ControlFlowAction", "owns attribute", "b : Boolean", "1 Boolean attribute", "ControlFlowAction",
           "`attribute b : Boolean;` (with optional default)",
           "Unknown if b is missing or not Boolean.",
           depends_on=f"{r}:OB_01a"))

    add(ob(r, "OB_02", "a", "behavior", "First multi-branch conditional assigns i := 0 when i < 0.",
           "Conditional_1", "branches on i < 0", "assign i := 0", "branch 1 of 3", "ControlFlowAction",
           "`if i < 0 { assign i := 0; }` or equivalent decision/guard branch",
           "Unknown if guard condition is altered (e.g. `<=`) or assignment omitted.",
           depends_on=f"{r}:OB_01b"))
    add(ob(r, "OB_02", "b", "behavior", "First multi-branch conditional assigns i := 1 when i == 0 (else-if branch).",
           "Conditional_1", "else-if branches on i == 0", "assign i := 1", "branch 2 of 3", "ControlFlowAction",
           "`else if i == 0 { assign i := 1; }` or equivalent mutually exclusive branch",
           "Unknown if not mutually exclusive with branch 1 or assignment omitted.",
           depends_on=f"{r}:OB_02a"))
    add(ob(r, "OB_02", "c", "behavior", "First multi-branch conditional increments i by 1 in the otherwise (else) branch.",
           "Conditional_1", "else branches", "assign i := i + 1", "branch 3 of 3", "ControlFlowAction",
           "`else { assign i := i + 1; }` or equivalent default branch",
           "Unknown if else branch missing or updates wrong variable.",
           depends_on=f"{r}:OB_02b"))

    add(ob(r, "OB_03", "a", "behavior", "A second sequential conditional increments i by 1 whenever i > 0.",
           "Conditional_2", "executes after Conditional_1 and branches on i > 0", "assign i := i + 1", "1 single-branch if", "ControlFlowAction",
           "`then if i > 0 { assign i := i + 1; }` (sequentially after Conditional_1)",
           "Unknown if not sequenced after Conditional_1 or guard/update altered.",
           depends_on=f"{r}:OB_02c"))

    add(ob(r, "OB_04", "a", "behavior", "Named loop step aLoop executes after Conditional_2, decrementing i by 1 while i > 0 until b becomes true.",
           "aLoop", "loops with both while and until guards", "while (i > 0) { assign i := i - 1; } until b", "1 named loop (`aLoop`)", "ControlFlowAction",
           "`then while i > 0 action aLoop { assign i := i - 1; } until b;` or equivalent named `loop aLoop` with both `while i > 0` and `until b` conditions",
           "Unknown if loop is unnamed, missing either `while i > 0` or `until b`, or not sequenced after Conditional_2.",
           depends_on=f"{r}:OB_01c|{r}:OB_03a"))

    add(ob(r, "OB_05", "a", "behavior", "Sequential while-loop after aLoop decrements i by 1 while i > 0.",
           "WhileLoop_2", "loops while i > 0", "assign i := i - 1", "1 while-loop", "ControlFlowAction",
           "`then while i > 0 { assign i := i - 1; }`",
           "Unknown if merged with aLoop or missing sequencing.",
           depends_on=f"{r}:OB_04a"))
    add(ob(r, "OB_05", "b", "behavior", "Unconditional loop after the while-loop decrements i by 1 until b holds.",
           "UntilLoop", "loops unconditionally until b", "assign i := i - 1; until b", "1 loop-until", "ControlFlowAction",
           "`then loop { assign i := i - 1; } until b;`",
           "Unknown if given a leading while-guard or omitted.",
           depends_on=f"{r}:OB_05a"))

    add(ob(r, "OB_06", "a", "behavior", "Final for-loop iterates integer n over (1, 2, 3), multiplying i by n on each step.",
           "ForLoop", "iterates n in (1, 2, 3)", "assign i := i * n", "3-element sequence (1, 2, 3)", "ControlFlowAction",
           "`then for n : Integer in (1, 2, 3) { assign i := i * n; }` (or `1..3`)",
           "Unknown if sequence differs from (1,2,3), multiplication omitted, or not sequenced last.",
           depends_on=f"{r}:OB_05b"))

    # =========================================================================
    # 8. dev_src04_074 (Transport2 temporal behavior & time-varying pwrLevel)
    # =========================================================================
    r = "dev_src04_074"
    add(ob(r, "OB_01", "a", "constraints", "Duration quantities in Transport2 use seconds as the unit of duration.",
           "Transport2", "uses duration unit", "SI::s (seconds)", "SI seconds", "Transport2",
           "Imports `SI` / `ISQ` and expresses durations in `[SI::s]` or `[s]`",
           "Unknown if durations are unitless bare numbers without seconds unit."))

    add(ob(r, "OB_02", "a", "elements", "Define item type PwrCmd encapsulating an integer attribute pwrLevel.",
           "PwrCmd", "defines item def with attribute", "pwrLevel : Integer", "1 item def + 1 Integer attribute", "package",
           "`item def PwrCmd { attribute pwrLevel : Integer; }` (singleton multiplicity)",
           "Unknown if PwrCmd is not an item def or pwrLevel is not Integer."))

    add(ob(r, "OB_03", "a", "elements", "Component Transport2 declares startTime, duration attribute elapseTime, and output item pwrCmd : PwrCmd.",
           "Transport2", "declares temporal & output features", "startTime, elapseTime, out item pwrCmd : PwrCmd", "3 features", "Transport2",
           "part def Transport2 with startTime, elapseTime (DurationValue/TimeValue), and `out item pwrCmd : PwrCmd` (or port/item output)",
           "Unknown if pwrCmd lacks output direction or startTime/elapseTime is missing.",
           depends_on=f"{r}:OB_02a"))
    add(ob(r, "OB_03", "b", "constraints", "Transport2 sets local clock currentTime equal to startTime + elapseTime.",
           "Transport2", "binds local clock", "currentTime = startTime + elapseTime", "equality binding/constraint", "Transport2",
           "Feature value `currentTime = startTime + elapseTime` or asserted equality constraint (or redefinition of inherited clock)",
           "Unknown if formula is only in comments or uses wrong arithmetic.",
           depends_on=f"{r}:OB_03a"))

    add(ob(r, "OB_04", "a", "behavior", "Transport2 defines overall timeslice portionOfLife with start snapshot setting elapseTime = 0 s and pwrCmd.pwrLevel = 0.",
           "Transport2::portionOfLife::start", "initializes at start snapshot", "elapseTime == 0 [s] and pwrCmd.pwrLevel == 0", "0 s, pwrLevel 0", "Transport2::portionOfLife",
           "Formal `timeslice portionOfLife` with `snapshot start` binding/asserting `elapseTime = 0 [SI::s]` and `pwrCmd.pwrLevel = 0`",
           "Unknown if modeled without formal timeslice/snapshot or values are only non-asserted constraints/comments.",
           depends_on=f"{r}:OB_01a|{r}:OB_03a"))
    add(ob(r, "OB_04", "b", "behavior", "Transport2::portionOfLife concludes at done snapshot with elapseTime = 2 s and pwrCmd.pwrLevel = 1.",
           "Transport2::portionOfLife::done", "concludes at done snapshot", "elapseTime == 2 [s] and pwrCmd.pwrLevel == 1", "2 s, pwrLevel 1", "Transport2::portionOfLife",
           "`snapshot done` inside `portionOfLife` binding/asserting `elapseTime = 2 [SI::s]` and `pwrCmd.pwrLevel = 1`",
           "Unknown if non-asserted or values/units mismatch.",
           depends_on=f"{r}:OB_04a"))

    add(ob(r, "OB_05", "a", "behavior", "Intermediate timeslice transportPeriod spans from start snapshot at elapseTime = 1 s to done snapshot at elapseTime = 1.5 s.",
           "Transport2::transportPeriod", "spans start to done snapshots", "start: 1 s, done: 1.5 s", "1 s to 1.5 s", "Transport2",
           "Formal `timeslice transportPeriod` with `snapshot start` at `1 [SI::s]` and `snapshot done` at `1.5 [SI::s]`",
           "Unknown if start/done boundary times are omitted or non-asserted.",
           depends_on=f"{r}:OB_01a|{r}:OB_03a"))
    add(ob(r, "OB_05", "b", "constraints", "During transportPeriod, pwrCmd.pwrLevel varies dynamically as twice the numeric value of elapseTime.",
           "Transport2::transportPeriod", "enforces dynamic relation", "pwrCmd.pwrLevel == 2 * numeric(elapseTime)", "factor 2", "Transport2::transportPeriod",
           "Asserted constraint or binding `pwrCmd.pwrLevel == 2 * (elapseTime / 1 [SI::s])` (or equivalent dimensionally valid formula)",
           "Unknown if constraint is passive/unasserted or omits unit stripping causing dimensional mismatch.",
           depends_on=f"{r}:OB_05a"))

    # =========================================================================
    # 9. dev_src04_076 (8.4.5 Constraining Decomposition: Vehicle & 2 variants)
    # =========================================================================
    r = "dev_src04_076"
    add(ob(r, "OB_02", "a", "elements", "Define core component types: Vehicle, Chassis Assembly, Wheel, LugBolt, RollBar, Engine, and Cylinder.",
           "Package", "defines 7 core part defs", "Vehicle, ChassisAssembly, Wheel, LugBolt, RollBar, Engine, Cylinder", "7 part definitions", "package",
           "Seven part defs (minor spacing/naming like `ChassisAssembly` or `'Chassis Assembly'` equivalent)",
           "Unknown if any of the 7 types is missing."))
    add(ob(r, "OB_02", "b", "relations", "Define HeavyRollBar and LightRollBar each specializing RollBar.",
           "HeavyRollBar, LightRollBar", "specialize", "RollBar", "2 specializations", "package",
           "`part def HeavyRollBar :> RollBar` and `part def LightRollBar :> RollBar`",
           "Unknown if either subtype is missing or does not specialize RollBar.",
           depends_on=f"{r}:OB_02a"))

    add(ob(r, "OB_03", "a", "relations", "Baseline Vehicle comprises 1 Chassis Assembly chs.",
           "Vehicle", "composes", "chs : ChassisAssembly[1]", "[1]", "Vehicle",
           "`part chs : ChassisAssembly[1]` (default singleton [1] allowed)",
           "Unknown if multiplicity allows 0 or >1.",
           depends_on=f"{r}:OB_02a"))
    add(ob(r, "OB_03", "b", "relations", "Baseline Vehicle comprises 1 Engine eng.",
           "Vehicle", "composes", "eng : Engine[1]", "[1]", "Vehicle",
           "`part eng : Engine[1]` (default singleton [1] allowed)",
           "Unknown if multiplicity allows 0 or >1.",
           depends_on=f"{r}:OB_02a"))
    add(ob(r, "OB_03", "c", "relations", "Chassis Assembly houses 0..1 RollBar rb.",
           "ChassisAssembly", "composes", "rb : RollBar[0..1]", "[0..1]", "ChassisAssembly",
           "`part rb : RollBar[0..1]` inside ChassisAssembly",
           "Unknown if multiplicity differs from [0..1].",
           depends_on=f"{r}:OB_02a"))
    add(ob(r, "OB_03", "d", "relations", "Chassis Assembly houses 4 Wheels w.",
           "ChassisAssembly", "composes", "w : Wheel[4]", "[4]", "ChassisAssembly",
           "`part w : Wheel[4]` inside ChassisAssembly",
           "Unknown if multiplicity differs from [4].",
           depends_on=f"{r}:OB_02a"))
    add(ob(r, "OB_03", "e", "relations", "Each Wheel contains 6..10 LugBolts lb.",
           "Wheel", "composes", "lb : LugBolt[6..10]", "[6..10]", "Wheel",
           "`part lb : LugBolt[6..10]` inside Wheel",
           "Unknown if multiplicity differs from [6..10].",
           depends_on=f"{r}:OB_02a"))
    add(ob(r, "OB_03", "f", "relations", "Engine contains 4..8 Cylinders cyl.",
           "Engine", "composes", "cyl : Cylinder[4..8]", "[4..8]", "Engine",
           "`part cyl : Cylinder[4..8]` inside Engine",
           "Unknown if multiplicity differs from [4..8].",
           depends_on=f"{r}:OB_02a"))

    add(ob(r, "OB_04", "a", "relations", "Variant vehicle model 1 specializes/extends the baseline Vehicle.",
           "VehicleModel1", "specializes", "Vehicle", "1 specialization", "package",
           "`part vehicleModel1 : Vehicle` or `part def VehicleModel1 :> Vehicle`",
           "Unknown if defined independently without typing/specializing Vehicle.",
           depends_on=f"{r}:OB_03a|{r}:OB_03b"))
    add(ob(r, "OB_04", "b", "relations", "Variant vehicle model 2 specializes/extends the baseline Vehicle.",
           "VehicleModel2", "specializes", "Vehicle", "1 specialization", "package",
           "`part vehicleModel2 : Vehicle` or `part def VehicleModel2 :> Vehicle`",
           "Unknown if defined independently without typing/specializing Vehicle.",
           depends_on=f"{r}:OB_03a|{r}:OB_03b"))

    add(ob(r, "OB_05", "a", "relations", "Variant vehicle model 1 narrows chs.rb to 0..1 LightRollBar.",
           "VehicleModel1::chs::rb", "redefines type and multiplicity", "LightRollBar[0..1]", "[0..1]", "VehicleModel1",
           "Redefinition of `chs.rb` typed by `LightRollBar[0..1]`",
           "Unknown if introduces a new sibling instead of redefining inherited `rb`, or forces [1] instead of [0..1].",
           depends_on=f"{r}:OB_02b|{r}:OB_03c|{r}:OB_04a"))
    add(ob(r, "OB_05", "b", "relations", "Variant vehicle model 1 fixes eng.cyl to exactly 4 Cylinders.",
           "VehicleModel1::eng::cyl", "redefines multiplicity", "Cylinder[4]", "[4]", "VehicleModel1",
           "Redefinition of `eng.cyl` with multiplicity `[4]`",
           "Unknown if declared as new unlinked feature rather than redefining `cyl`.",
           depends_on=f"{r}:OB_03f|{r}:OB_04a"))
    add(ob(r, "OB_05", "c", "constraints", "Variant vehicle model 1 constrains total lugBolts across all four wheels to 24.",
           "VehicleModel1", "constrains aggregate count", "total(chs.w.lb) == 24", "total = 24", "VehicleModel1",
           "Either asserted aggregate constraint `size(chs.w.lb) == 24` (with SequenceFunctions::size imported) OR tightening `chs.w.lb` to `[6]` (mathematically equivalent given `w[4]` and `lb[6..10]`)",
           "Unknown if aggregate `size()` is unresolved due to missing import or constraint is non-asserted.",
           depends_on=f"{r}:OB_03d|{r}:OB_03e|{r}:OB_04a"))

    add(ob(r, "OB_06", "a", "relations", "Variant vehicle model 2 omits the roll bar (multiplicity [0] for chs.rb).",
           "VehicleModel2::chs::rb", "redefines multiplicity to zero", "rb[0]", "[0]", "VehicleModel2",
           "Redefinition `part :>> rb[0];` inside `chs`",
           "Unknown if merely unmentioned (leaving inherited [0..1]) instead of explicitly restricting to [0].",
           depends_on=f"{r}:OB_03c|{r}:OB_04b"))
    add(ob(r, "OB_06", "b", "relations", "Variant vehicle model 2 restricts each wheel to 6..7 lug bolts lb.",
           "VehicleModel2::chs::w::lb", "redefines multiplicity", "LugBolt[6..7]", "[6..7]", "VehicleModel2",
           "Redefinition of `chs.w.lb` with multiplicity `[6..7]`",
           "Unknown if only total count is constrained without per-wheel [6..7] bound.",
           depends_on=f"{r}:OB_03e|{r}:OB_04b"))
    add(ob(r, "OB_06", "c", "relations", "Variant vehicle model 2 configures eng with 6..8 cylinders.",
           "VehicleModel2::eng::cyl", "redefines multiplicity", "Cylinder[6..8]", "[6..8]", "VehicleModel2",
           "Redefinition of `eng.cyl` with multiplicity `[6..8]`",
           "Unknown if left at baseline [4..8].",
           depends_on=f"{r}:OB_03f|{r}:OB_04b"))

    # =========================================================================
    # 10. dev_src04_083 (Monitored concurrent activity & forced termination)
    # =========================================================================
    r = "dev_src04_083"
    add(ob(r, "OB_02", "a", "elements", "Define three reusable operations: monitor critical activity, execute critical activity, and wait for timeout.",
           "Package", "defines 3 reusable action defs", "Monitor, CriticalActivity, WaitForTimeout", "3 action definitions", "package",
           "Three distinct `action def` declarations for monitoring, executing the critical activity, and waiting for timeout",
           "Unknown if operations are only inline unnamed steps without reusable definitions."))

    add(ob(r, "OB_03", "a", "behavior", "Upon starting, the monitored activity immediately forks into two parallel branches.",
           "MonitoredActivity", "forks from start", "2 concurrent branches", "1 start -> fork -> 2 outgoing transitions", "MonitoredActivity",
           "`first start; then fork f;` (or explicit `fork` with 2 outgoing successions to branch 1 and branch 2)",
           "Unknown if start-to-fork entry or fork node is missing.",
           depends_on=f"{r}:OB_02a"))

    add(ob(r, "OB_04", "a", "behavior", "First parallel branch performs the monitoring action and the critical activity operation.",
           "Branch_1", "performs", "monitoring action + critical activity action", "2 actions in branch 1", "MonitoredActivity",
           "Branch 1 invoking both monitoring and critical-activity usages (sequentially or concurrently within branch 1)",
           "Unknown if either monitoring or critical activity is missing from branch 1.",
           depends_on=f"{r}:OB_03a"))
    add(ob(r, "OB_04", "b", "behavior", "First parallel branch follows its tasks with an internal termination step.",
           "Branch_1", "terminates with", "internal terminate action", "1 internal termination step", "MonitoredActivity",
           "`terminate` action step at the end of branch 1 (distinguishable from or leading to the shared stop step)",
           "Unknown if branch 1 transitions directly without an internal termination step when required, or terminates an unrelated target.",
           depends_on=f"{r}:OB_04a"))

    add(ob(r, "OB_05", "a", "behavior", "Second parallel branch performs the timeout wait action.",
           "Branch_2", "performs", "timeout wait action", "1 action in branch 2", "MonitoredActivity",
           "Branch 2 executing a usage of the timeout-wait action (e.g. `accept after ...` or typed timeout wait action)",
           "Unknown if timeout wait is not on the second fork branch.",
           depends_on=f"{r}:OB_03a"))

    add(ob(r, "OB_06", "a", "behavior", "Both parallel paths transition directly to a shared stop step (without blocking join).",
           "Branch_1, Branch_2", "transition directly to", "shared stop step", "2 incoming transitions to 1 shared stop step", "MonitoredActivity",
           "Both branch 1 and branch 2 have direct `then stop` / `first ... then stop` (or via merge) into the single shared stop node — NOT a synchronizing `join` that waits for both",
           "Unknown if a synchronizing `join` is inserted (which would prevent timeout from aborting a hung critical task).",
           depends_on=f"{r}:OB_04b|{r}:OB_05a"))
    add(ob(r, "OB_06", "b", "behavior", "Shared stop step is configured to formally terminate the enclosing monitored activity.",
           "SharedStopStep", "terminates", "enclosing MonitoredActivity", "formal `terminate` targeting enclosing activity", "MonitoredActivity",
           "`terminate` action targeting enclosing activity (`terminate this;` / `terminate monitoredActivity;` / implicit enclosing terminate)",
           "Unknown if `stop` is an ordinary empty action or `done` without formal `terminate` semantics.",
           depends_on=f"{r}:OB_06a"))

    add(ob(r, "OB_07", "a", "behavior", "Termination semantics halts all remaining concurrent execution regardless of whether branch 1 or timeout finishes first.",
           "MonitoredActivity", "enforces race-to-terminate semantics", "first arriving branch halts remaining concurrent execution", "no blocking join + enclosing termination target", "MonitoredActivity",
           "Confirmed absence of blocking join plus formal `terminate` on the enclosing workflow scope (not only terminating a single sub-branch)",
           "Unknown if `terminate` targets only one sub-action instead of the enclosing activity or if branch reachability is broken.",
           depends_on=f"{r}:OB_06a|{r}:OB_06b"))

    # =========================================================================
    # 11. dev_src04_084 (Explicit lifecycle termination: workflow & processor)
    # =========================================================================
    r = "dev_src04_084"
    add(ob(r, "OB_02", "a", "elements", "Define a workflow process action type.",
           "Package", "defines action def", "WorkflowProcess", "1 action definition", "package",
           "`action def WorkflowProcess`",
           "Unknown if declared as part/item instead of action def."))
    add(ob(r, "OB_02", "b", "elements", "Define a processor component that owns an internal process action.",
           "Processor", "owns", "internalProcess action", "1 part def + 1 owned action usage", "Processor",
           "`part def Processor` owning composite `action internalProcess` (or `perform action`)",
           "Unknown if internal process is modeled as external `ref` rather than owned action."))
    add(ob(r, "OB_02", "c", "relations", "Processor component maintains a reference to an active workflow process.",
           "Processor", "references", "activeWorkflowProcess : WorkflowProcess", "1 ref action usage", "Processor",
           "`ref action activeWorkflowProcess : WorkflowProcess` inside Processor",
           "Unknown if modeled as owned composite action instead of a reference.",
           depends_on=f"{r}:OB_02a|{r}:OB_02b"))

    add(ob(r, "OB_03", "a", "elements", "Define termination operation named terminateProcessing accepting a target processor instance as an input parameter.",
           "Package", "defines action", "terminateProcessing(in targetProcessor : Processor)", "1 named action + 1 in Processor parameter", "package",
           "`action def terminateProcessing` or `action terminateProcessing` with `in targetProcessor : Processor`",
           "Unknown if name differs or Processor input parameter is omitted.",
           depends_on=f"{r}:OB_02b"))

    add(ob(r, "OB_04", "a", "behavior", "First step of terminateProcessing forcibly terminates the referenced workflow process executing on the target processor.",
           "terminateProcessing", "terminates (step 1)", "targetProcessor.activeWorkflowProcess", "formal `terminate` targeting referenced workflow", "terminateProcessing",
           "`terminate targetProcessor.activeWorkflowProcess;` (formal SysML v2 terminate action)",
           "Unknown if only described in comments or targets wrong feature.",
           depends_on=f"{r}:OB_02c|{r}:OB_03a"))
    add(ob(r, "OB_04", "b", "behavior", "Second step of terminateProcessing terminates the target processor component itself.",
           "terminateProcessing", "terminates (step 2)", "targetProcessor", "formal `terminate` targeting processor", "terminateProcessing",
           "`terminate targetProcessor;` (formal SysML v2 terminate action)",
           "Unknown if only described in comments or omits processor termination.",
           depends_on=f"{r}:OB_03a"))
    add(ob(r, "OB_04", "c", "behavior", "The two termination steps execute sequentially: referenced workflow process first, then processor component second.",
           "terminateProcessing", "orders steps sequentially", "step1(workflow) then step2(processor)", "strict succession step1 -> step2", "terminateProcessing",
           "`first termWorkflow then termProcessor;` or `then terminate targetProcessor;`",
           "Unknown if steps are unordered/concurrent or reversed.",
           depends_on=f"{r}:OB_04a|{r}:OB_04b"))

    # =========================================================================
    # 12. dev_src05_092 (Lawnmower assembly, engine, force loop, bolt variants)
    # =========================================================================
    r = "dev_src05_092"
    add(ob(r, "OB_02", "a", "elements", "Lawnmower comprises an engine with mass 190.",
           "Lawnmower", "owns with attribute", "engine (mass = 190)", "1 engine, mass=190", "Lawnmower",
           "part engine with mass bound to 190 (unit consistent or scalar if unit unspecified in prompt)",
           "Unknown if mass 190 omitted or contradictory."))
    add(ob(r, "OB_02", "b", "elements", "Lawnmower comprises a blade with diameter 24 and mass 5.",
           "Lawnmower", "owns with attributes", "blade (diameter = 24, mass = 5)", "1 blade, d=24, m=5", "Lawnmower",
           "part blade with diameter = 24 and mass = 5",
           "Unknown if either diameter or mass is omitted."))
    add(ob(r, "OB_02", "c", "elements", "Lawnmower comprises a blue deck with mass 50.",
           "Lawnmower", "owns with attributes", "deck (color = blue, mass = 50)", "1 deck, color=blue, m=50", "Lawnmower",
           "part deck with color = \"blue\"/Color::blue and mass = 50",
           "Unknown if color or mass is omitted."))
    add(ob(r, "OB_02", "d", "elements", "Lawnmower comprises a handle.",
           "Lawnmower", "owns", "handle[1]", "1 handle", "Lawnmower",
           "part handle inside Lawnmower",
           "Unknown if handle is omitted."))
    add(ob(r, "OB_02", "e", "elements", "Lawnmower comprises four wheels.",
           "Lawnmower", "owns", "wheels[4]", "4 wheels", "Lawnmower",
           "part wheels[4] or 4 distinct wheel usages inside Lawnmower",
           "Unknown if wheel count != 4."))
    add(ob(r, "OB_02", "f", "elements", "Each wheel comprises a rim with diameter 5, width 2, and mass 4.",
           "Wheel", "owns with attributes", "rim (diameter=5, width=2, mass=4)", "d=5, w=2, m=4", "Wheel",
           "Wheel owning rim with diameter=5, width=2, mass=4",
           "Unknown if any rim attribute is omitted.",
           depends_on=f"{r}:OB_02e"))
    add(ob(r, "OB_02", "g", "elements", "Each wheel comprises a tire with standard tread and mass 5.",
           "Wheel", "owns with attributes", "tire (tread=standard, mass=5)", "tread=standard, m=5", "Wheel",
           "Wheel owning tire with tread=\"standard\"/enum and mass=5",
           "Unknown if tread or mass is omitted.",
           depends_on=f"{r}:OB_02e"))

    add(ob(r, "OB_03", "a", "relations", "Structural connection joins engine to deck.",
           "Lawnmower", "connects", "engine <-> deck", "1 structural connection", "Lawnmower",
           "Formal `connection`/`connect` or `interface` linking engine and deck",
           "Unknown if missing.",
           depends_on=f"{r}:OB_02a|{r}:OB_02c"))
    add(ob(r, "OB_03", "b", "relations", "Structural connection joins engine to blade.",
           "Lawnmower", "connects", "engine <-> blade", "1 structural connection", "Lawnmower",
           "Formal `connection`/`connect` or `interface` linking engine and blade",
           "Unknown if missing.",
           depends_on=f"{r}:OB_02a|{r}:OB_02b"))
    add(ob(r, "OB_03", "c", "relations", "Structural connection joins deck to handle.",
           "Lawnmower", "connects", "deck <-> handle", "1 structural connection", "Lawnmower",
           "Formal `connection`/`connect` or `interface` between deck and handle",
           "Unknown if missing.",
           depends_on=f"{r}:OB_02c|{r}:OB_02d"))
    add(ob(r, "OB_03", "d", "relations", "Four pins structurally mount each of the four wheels to the deck.",
           "Lawnmower", "connects via 4 pins", "each wheel <-> deck (4 pins)", "4 pin connections/mounting links", "Lawnmower",
           "4 pin connections or 4 pin parts + mounting connections linking each wheel to the deck",
           "Unknown if fewer than 4 mounts or pins are only mentioned in comments.",
           depends_on=f"{r}:OB_02c|{r}:OB_02e"))

    add(ob(r, "OB_04", "a", "behavior", "The cutgrass action performs a three-step sequence: start engine, push mower, and shutoff mower.",
           "CutGrass", "performs ordered sequence", "startEngine -> pushMower -> shutoffMower", "3 ordered steps", "Lawnmower_or_CutGrass",
           "Action `cutgrass`/`CutGrass` containing all 3 sub-actions ordered by `first`/`then` successions",
           "Unknown if steps are unordered or any step is omitted."))

    add(ob(r, "OB_05", "a", "elements", "Engine has iron material and minimum operating temperature 0.",
           "Engine", "declares attributes", "material = iron, minOperatingTemp = 0", "2 attributes", "Engine",
           "Engine attributes binding material = iron (enum/string) and minimum operating temperature = 0",
           "Unknown if either attribute or value is omitted.",
           depends_on=f"{r}:OB_02a"))
    add(ob(r, "OB_05", "b", "elements", "Engine contains piston (diameter 1, mass 3), connecting rod, crankshaft (mass 5), crankshaft bearing (mass 2), and engine block (mass 6).",
           "Engine", "owns 5 subcomponents with attributes", "piston(d=1,m=3), connectingRod, crankshaft(m=5), crankshaftBearing(m=2), engineBlock(m=6)", "5 parts + 5 numeric values", "Engine",
           "Five composite parts inside Engine with all specified diameter/mass bindings",
           "Unknown if any subpart or specified numeric attribute is omitted.",
           depends_on=f"{r}:OB_02a"))

    add(ob(r, "OB_06", "a", "relations", "Five directional connectors link mating output and input force ports in a closed loop: piston -> connecting rod -> crankshaft -> bearing -> engine block -> piston.",
           "Engine", "connects mating force ports in closed loop", "piston -> rod -> crankshaft -> bearing -> block -> piston", "5 directional force-port connectors", "Engine",
           "Directional force ports (out/in or conjugated `~ForcePort`) and 5 connectors/flows closing the 5-edge cycle",
           "Unknown if loop is open (<5 links), undirected, or connects non-mating ports.",
           depends_on=f"{r}:OB_05b"))

    add(ob(r, "OB_07", "a", "elements", "Connecting rod offers two bolt variants with length 2.",
           "ConnectingRod", "offers 2 bolt variants", "2 variants, each length = 2", "2 variants, length=2", "ConnectingRod",
           "SysML v2 `variation`/`variant` or two specialized bolt definitions/usages owned/offered by ConnectingRod with length = 2",
           "Unknown if length = 2 is missing or variants are not associated with ConnectingRod.",
           depends_on=f"{r}:OB_05b"))
    add(ob(r, "OB_07", "b", "elements", "First connecting-rod bolt variant is steel with mass 2.5.",
           "SteelBoltVariant", "specifies material & mass", "material = steel, mass = 2.5", "steel, mass=2.5", "ConnectingRod",
           "Variant with material = steel and mass = 2.5",
           "Unknown if material or mass differs.",
           depends_on=f"{r}:OB_07a"))
    add(ob(r, "OB_07", "c", "elements", "Second connecting-rod bolt variant is aluminum with mass 2.0.",
           "AluminumBoltVariant", "specifies material & mass", "material = aluminum, mass = 2.0", "aluminum, mass=2.0", "ConnectingRod",
           "Variant with material = aluminum and mass = 2.0",
           "Unknown if material or mass differs.",
           depends_on=f"{r}:OB_07a"))

    return items


def sha256_lf(path: Path) -> str:
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def build_and_validate(out_dir: Path) -> None:
    # 1. Load source 69-item table verbatim
    with REQ_ITEMS_CSV.open(encoding="utf-8") as f:
        orig_rows = list(csv.DictReader(f))
    if len(orig_rows) != 69:
        raise ValueError(f"Expected 69 rows in requirement_items.csv, found {len(orig_rows)}")
    orig_map = {(r["requirement"], r["original_id"]): r["sentence"] for r in orig_rows}

    # 2. Build atomic obligations & inject verbatim source_sentence
    obligations = build_atomic_obligations()
    seen_ids: set[str] = set()
    by_orig: dict[tuple[str, str], list[str]] = defaultdict(list)

    for row in obligations:
        key = (row["requirement"], row["original_id"])
        if key not in orig_map:
            raise ValueError(f"Unknown (requirement, original_id): {key}")
        if key in SUBSUMED_OVERVIEWS:
            raise ValueError(f"Conflict: {key} marked subsumed AND has atomic obligations!")
        row["source_sentence"] = orig_map[key]
        nid = row["new_id"]
        if nid in seen_ids:
            raise ValueError(f"Duplicate new_id: {nid}")
        seen_ids.add(nid)
        if row["dimension"] not in VALID_DIMENSIONS:
            raise ValueError(f"Invalid dimension {row['dimension']} on {nid}")
        if row["necessity"] not in VALID_NECESSITIES:
            raise ValueError(f"Invalid necessity {row['necessity']} on {nid}")
        if row["task_change_type"] not in VALID_CHANGE_TYPES:
            raise ValueError(f"Invalid task_change_type {row['task_change_type']} on {nid}")
        for req_col in ("atomic_claim", "subject", "predicate", "object", "quantifier_or_bound", "scope", "acceptable_equivalents", "unknown_conditions"):
            if not row[req_col].strip():
                raise ValueError(f"Empty required field {req_col} on {nid}")
        by_orig[key].append(nid)

    # 3. Validate dependency graph (all refs exist + acyclic)
    adj: dict[str, list[str]] = {}
    for row in obligations:
        deps = [d.strip() for d in row["depends_on"].split("|") if d.strip()]
        for d in deps:
            if d not in seen_ids:
                raise ValueError(f"Dangling depends_on {d} in {row['new_id']}")
        adj[row["new_id"]] = deps

    color: dict[str, int] = {}

    def dfs(u: str) -> None:
        color[u] = 1
        for v in adj.get(u, []):
            if color.get(v, 0) == 1:
                raise ValueError(f"Cycle detected in depends_on involving {u} -> {v}")
            if color.get(v, 0) == 0:
                dfs(v)
        color[u] = 2

    for nid in seen_ids:
        if color.get(nid, 0) == 0:
            dfs(nid)

    # 4. Verify 100% coverage of all 69 original items and build ID mapping table
    mapping_rows: list[dict[str, Any]] = []
    for orig_r in orig_rows:
        key = (orig_r["requirement"], orig_r["original_id"])
        if key in SUBSUMED_OVERVIEWS:
            info = SUBSUMED_OVERVIEWS[key]
            mapping_rows.append(
                {
                    "requirement": orig_r["requirement"],
                    "original_id": orig_r["original_id"],
                    "mapping_status": "subsumed_overview_no_double_count",
                    "n_atomic_obligations": 0,
                    "new_ids": "",
                    "covered_by_note": info["covered_by"],
                    "rationale": info["rationale"],
                    "source_sentence": orig_r["sentence"],
                }
            )
        else:
            nids = by_orig.get(key, [])
            if not nids:
                raise ValueError(f"Unmapped original item: {key}")
            mapping_rows.append(
                {
                    "requirement": orig_r["requirement"],
                    "original_id": orig_r["original_id"],
                    "mapping_status": "decomposed_atomic" if len(nids) > 1 else "kept_atomic_1to1",
                    "n_atomic_obligations": len(nids),
                    "new_ids": "|".join(nids),
                    "covered_by_note": "",
                    "rationale": "Split into single-judgment atomic obligations." if len(nids) > 1 else "Already single-judgment atomic obligation.",
                    "source_sentence": orig_r["sentence"],
                }
            )

    out_dir.mkdir(parents=True, exist_ok=True)

    def write_csv(name: str, rows: list[dict[str, Any]]) -> Path:
        p = out_dir / name
        with p.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        return p

    ob_path = write_csv("obligations_v2.csv", obligations)
    map_path = write_csv("obligations_v2_id_mapping.csv", mapping_rows)

    # 5. Summary statistics & SHA-256 manifest
    by_req = defaultdict(list)
    for row in obligations:
        by_req[row["requirement"]].append(row)
    dim_counts = Counter(row["dimension"] for row in obligations)
    orig_status_counts = Counter(row["mapping_status"] for row in mapping_rows)

    manifest = {
        "bank_version": BANK_VERSION,
        "status": "draft_pending_independent_reviewer_verification",
        "source_input": "research/results/phase3_thesis_agent/two_track_review/evidence/requirement_items.csv",
        "source_input_sha256_lf": sha256_lf(REQ_ITEMS_CSV),
        "obligations_v2_sha256_lf": sha256_lf(ob_path),
        "id_mapping_sha256_lf": sha256_lf(map_path),
        "n_requirements": len(by_req),
        "n_original_items": len(orig_rows),
        "n_subsumed_overview_items": orig_status_counts["subsumed_overview_no_double_count"],
        "n_decomposed_or_kept_items": len(orig_rows) - orig_status_counts["subsumed_overview_no_double_count"],
        "n_atomic_obligations_v2": len(obligations),
        "by_dimension": dict(sorted(dim_counts.items())),
        "historical_score_backfill": False,
        "calibration_only_notice": (
            "These 12 requirements were previously inspected in H3 development runs; they are restricted to "
            "development calibration only and must NOT be extrapolated as main-evaluation prevalence."
        ),
    }
    (out_dir / "OBLIGATIONS_V2_MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    # 6. Write review guide & stratified main-evaluation sampling specification
    md = [
        "# B1 书面需求独立评价清单（`v2.0-draft`）与评审说明",
        "",
        f"**版本**：`{BANK_VERSION}` ｜ **状态**：待独立评审者核验后冻结 ｜ **来源**：仅书面需求原文（`requirement_items.csv`，零候选/参考模型窥视，零历史分数回填）",
        "",
        "## 1. 清单指纹与总体规模",
        "",
        f"- **输入指纹**（`requirement_items.csv`, LF SHA-256）：`{manifest['source_input_sha256_lf']}`",
        f"- **新清单指纹**（`obligations_v2.csv`, LF SHA-256）：`{manifest['obligations_v2_sha256_lf']}`",
        f"- **旧新映射指纹**（`obligations_v2_id_mapping.csv`, LF SHA-256）：`{manifest['id_mapping_sha256_lf']}`",
        f"- **规模**：`{manifest['n_requirements']}` 题 / `{manifest['n_original_items']}` 个旧项 → 剔除 `{manifest['n_subsumed_overview_items']}` 个纯总述项防重复计分 + 将 `{manifest['n_decomposed_or_kept_items']}` 个实质项拆分为 **`{manifest['n_atomic_obligations_v2']}` 条单一可反驳原子义务**。",
        f"- **维度分布**：`elements`={dim_counts['elements']}、`relations`={dim_counts['relations']}、`constraints`={dim_counts['constraints']}、`behavior`={dim_counts['behavior']}。",
        "",
        "## 2. 按需求分布表（旧项 → 新原子义务）",
        "",
        "| 需求 ID | 旧项数 | 总述归并项 | 原子义务数 (`v2`) | `elements` | `relations` | `constraints` | `behavior` |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for req_id in sorted(by_req.keys()):
        r_obs = by_req[req_id]
        r_orig = sum(1 for x in orig_rows if x["requirement"] == req_id)
        r_sub = sum(1 for x in mapping_rows if x["requirement"] == req_id and x["mapping_status"] == "subsumed_overview_no_double_count")
        rc = Counter(x["dimension"] for x in r_obs)
        md.append(
            f"| `{req_id}` | {r_orig} | {r_sub} | **{len(r_obs)}** | {rc['elements']} | {rc['relations']} | {rc['constraints']} | {rc['behavior']} |"
        )

    md += [
        "",
        "## 3. 核心拆分原则与防重/防臆造规则",
        "",
        "1. **单行单判定**：每一行只表达一个可独立成立或违反的工程判断（如 `dev_src04_007 / OB_05` 拆为 `OB_05a`–`OB_05k` 共 11 条，严格对齐 `two_track_review/README.md` 示范粒度）。",
        "2. **禁止重复计分**：原 69 项中的 11 条纯总述/过渡句（如 `OB_01` 总览句、`dev_src04_011 / OB_05`、`dev_src04_084 / OB_05`）在 `obligations_v2_id_mapping.csv` 中显式记为 `subsumed_overview_no_double_count` 并列出覆盖它的小项范围，避免同一事实在总述与细项重复加分。",
        "3. **逻辑依赖显式化**：所有依赖项通过 `depends_on` 构成无环 DAG（已脚本校验零环、零悬空引用），评审时可区分“上游基础对象缺失导致的级联不可判定”与“独立违约”。",
        "4. **禁止无依据扩展**：未在书面需求中出现的额外设计细节不计缺失；等价合法写法在 `acceptable_equivalents` 中明示；语义或语法歧义明确写入 `unknown_conditions`，允许评审者标注 `unknown`（证据不足）。",
        "5. **增删改字段预留**：`task_change_type` 支持 `generation_new`、`revise_add`、`revise_preserve`、`revise_revoke`，可直接平滑扩展至 `Split 2B` 增量修改任务。",
        "6. **评审流程顺序**：须先由独立评审者仅审阅需求原文与本清单，核查是否存在**遗漏、重叠或过度拆解**；确认无误并锁定 `v2.0-frozen` 哈希后，才允许提供匿名候选模型，且评分表与本清单物理分离。",
        "",
        "## 4. 适用边界与主评价抽样设计（防触发子集外推）",
        "",
        "- **开发校准边界**：本 12 题在历史 H3 开发过程中已接触过候选模型，因此 `obligations_v2.csv`（12 题）**仅用于开发校准与评审协议演练**，不得直接当作主评价无偏覆盖率。",
        "- **主评价分层抽样方案（覆盖未触发者，事前约定）**：",
        "  - **抽样单位**：独立需求（`requirement_id`，避免同一需求跨模型重复计作独立样本）。",
        "  - **总体范围**：开发主实验为 `split1_dev_diag` 全部 75 条需求；留出/盲测冻结后按同样分层口径独立抽样。",
        "  - **分层维度（互斥完备四层）**：",
        "    - `S1`（首轮直通且未触发补全/修复信号）：按比例分层随机抽取 `25%`（设计权重 $w_1 = N_1 / n_1$）；",
        "    - `S2`（修复过程触发块级/删减/绑定剥离信号，如 A1 移交清单）：`100%` 普查（$w_2 = 1.0$）；",
        "    - `S3`（修复过程无信号但经多轮编译收敛，或编译未通过）：按比例分层随机抽取 `35%`（$w_3 = N_3 / n_3$）；",
        "    - `S4`（触发 D4 编译后补全）：`100%` 普查或按需求整群抽取 `>=50%`（$w_4 = N_4 / n_4$）。",
        "  - **加权估计与披露**：主表同时报告未加权受审子集结果与 Horvitz-Thompson 设计加权总体估计（及 `unknown` 上下界），严禁将触发子集比例直接外推至全样本。",
    ]
    (out_dir / "OBLIGATIONS_V2_REVIEW_GUIDE.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    print(
        f"B1 complete: {len(orig_rows)} original items ({orig_status_counts['subsumed_overview_no_double_count']} subsumed overviews) "
        f"-> {len(obligations)} atomic obligations (DAG & verbatim verified) -> {out_dir}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    build_and_validate(parser.parse_args().out)
