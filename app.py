import streamlit as st
import pandas as pd


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="SAP Reconciliation Copilot",
    page_icon="📊",
    layout="wide"
)


# ============================================================
# TITLE
# ============================================================

st.title("📊 SAP Reconciliation Copilot")

st.write(
    "A business intelligence assistant for analyzing "
    "Purchase Orders, Goods Receipts and reconciliation exceptions."
)


# ============================================================
# LOAD DATA
# ============================================================

po_header = pd.read_csv("data/po_header.csv")
po_item = pd.read_csv("data/po_item.csv")
gr_ir = pd.read_csv("data/gr_ir.csv")


# ============================================================
# RECONCILIATION CALCULATION
# ============================================================

reconciliation = po_item.merge(
    gr_ir[
        [
            "po_number",
            "item_no",
            "received_qty",
            "amount"
        ]
    ],
    on=["po_number", "item_no"],
    how="left"
)


# ============================================================
# DATA CLEANING
# ============================================================

reconciliation["received_qty"] = (
    reconciliation["received_qty"]
    .fillna(0)
)

reconciliation["amount"] = (
    reconciliation["amount"]
    .fillna(0)
)


# ============================================================
# OUTSTANDING QUANTITY
# ============================================================

reconciliation["outstanding_qty"] = (
    reconciliation["ordered_qty"]
    - reconciliation["received_qty"]
)


# ============================================================
# ORDERED VALUE
# ============================================================

reconciliation["ordered_value"] = (
    reconciliation["ordered_qty"]
    * reconciliation["unit_price"]
)


# ============================================================
# OUTSTANDING VALUE
# ============================================================

reconciliation["outstanding_value"] = (
    reconciliation["ordered_value"]
    - reconciliation["amount"]
)


# ============================================================
# RECONCILIATION STATUS
# ============================================================

def get_reconciliation_status(row):

    if row["received_qty"] == 0:
        return "🔴 Not Received"

    elif row["outstanding_qty"] <= 0:
        return "🟢 Completed"

    else:
        return "🟡 Partially Received"


reconciliation["status"] = reconciliation.apply(
    get_reconciliation_status,
    axis=1
)


# ============================================================
# RECONCILIATION KPIs
# ============================================================

total_ordered_qty = reconciliation[
    "ordered_qty"
].sum()

total_received_qty = reconciliation[
    "received_qty"
].sum()

total_outstanding_qty = reconciliation[
    "outstanding_qty"
].sum()


completion_percentage = (
    total_received_qty
    / total_ordered_qty
    * 100
    if total_ordered_qty > 0
    else 0
)


# ============================================================
# FINANCIAL KPIs
# ============================================================

total_po_value = reconciliation[
    "ordered_value"
].sum()

total_received_value = reconciliation[
    "amount"
].sum()

total_outstanding_value = reconciliation[
    "outstanding_value"
].sum()


financial_completion_percentage = (
    total_received_value
    / total_po_value
    * 100
    if total_po_value > 0
    else 0
)


# ============================================================
# STATUS COUNTS
# ============================================================

status_counts = reconciliation[
    "status"
].value_counts()


completed_count = status_counts.get(
    "🟢 Completed",
    0
)

partial_count = status_counts.get(
    "🟡 Partially Received",
    0
)

not_received_count = status_counts.get(
    "🔴 Not Received",
    0
)


# ============================================================
# EXCEPTION REPORT
# ============================================================

exceptions = reconciliation[
    reconciliation["outstanding_qty"] > 0
].copy()


exceptions = exceptions.sort_values(
    by="outstanding_value",
    ascending=False
)


# ============================================================
# EXCEPTION PRIORITY
# ============================================================

def get_priority(value):

    if value >= 500000:
        return "🔴 High"

    elif value >= 100000:
        return "🟡 Medium"

    else:
        return "🟢 Low"


exceptions["priority"] = exceptions[
    "outstanding_value"
].apply(get_priority)


# ============================================================
# RECOMMENDED ACTION
# ============================================================

def get_recommendation(priority, status):

    if priority == "🔴 High":

        return (
            "🚨 Immediate review required. "
            "Investigate GR/IR mismatch and receipt status."
        )

    elif priority == "🟡 Medium":

        return (
            "⚠️ Follow up with procurement/warehouse "
            "for pending receipt."
        )

    else:

        return (
            "ℹ️ Monitor pending quantity and "
            "follow up if required."
        )


exceptions["recommended_action"] = exceptions.apply(
    lambda row: get_recommendation(
        row["priority"],
        row["status"]
    ),
    axis=1
)


# ============================================================
# MATERIAL SUMMARY
# ============================================================

material_summary = (
    reconciliation
    .groupby("material_description")
    .agg(
        ordered_qty=("ordered_qty", "sum"),
        received_qty=("received_qty", "sum"),
        outstanding_qty=("outstanding_qty", "sum"),
        ordered_value=("ordered_value", "sum"),
        outstanding_value=("outstanding_value", "sum")
    )
    .reset_index()
)


# ============================================================
# HIGHEST OUTSTANDING PO
# ============================================================

if not reconciliation.empty:

    highest_outstanding = reconciliation.loc[
        reconciliation["outstanding_value"].idxmax()
    ]

else:

    highest_outstanding = None


# ============================================================
# DASHBOARD
# ============================================================

st.subheader("📈 Data Overview")

col1, col2, col3 = st.columns(3)


with col1:

    st.metric(
        "Purchase Orders",
        len(po_header)
    )


with col2:

    st.metric(
        "PO Items",
        len(po_item)
    )


with col3:

    st.metric(
        "GR/IR Documents",
        len(gr_ir)
    )


# ============================================================
# RECONCILIATION KPI DASHBOARD
# ============================================================

st.subheader("📊 Reconciliation KPIs")

kpi1, kpi2, kpi3, kpi4 = st.columns(4)


with kpi1:

    st.metric(
        "📦 Ordered Quantity",
        f"{total_ordered_qty:,.0f}"
    )


with kpi2:

    st.metric(
        "📥 Received Quantity",
        f"{total_received_qty:,.0f}"
    )


with kpi3:

    st.metric(
        "⏳ Outstanding Quantity",
        f"{total_outstanding_qty:,.0f}"
    )


with kpi4:

    st.metric(
        "📊 Completion %",
        f"{completion_percentage:.2f}%"
    )


# ============================================================
# FINANCIAL RECONCILIATION
# ============================================================

st.subheader("💰 Financial Reconciliation")

financial1, financial2, financial3, financial4 = st.columns(4)


with financial1:

    st.metric(
        "💰 Total PO Value",
        f"₹{total_po_value:,.2f}"
    )


with financial2:

    st.metric(
        "📥 Received Value",
        f"₹{total_received_value:,.2f}"
    )


with financial3:

    st.metric(
        "⏳ Outstanding Value",
        f"₹{total_outstanding_value:,.2f}"
    )


with financial4:

    st.metric(
        "📊 Financial Completion",
        f"{financial_completion_percentage:.2f}%"
    )


# ============================================================
# RECONCILIATION STATUS CHART
# ============================================================

st.subheader("📊 Reconciliation Status")

chart_data = pd.DataFrame({

    "Status": [
        "Completed",
        "Partially Received",
        "Not Received"
    ],

    "PO Count": [
        completed_count,
        partial_count,
        not_received_count
    ]
})


st.bar_chart(
    chart_data,
    x="Status",
    y="PO Count"
)


# ============================================================
# AUTOMATIC RECONCILIATION SUMMARY
# ============================================================

st.subheader("📋 Automatic Reconciliation Summary")

summary_col1, summary_col2, summary_col3 = st.columns(3)


with summary_col1:

    st.metric(
        "🟢 Completed POs",
        completed_count
    )


with summary_col2:

    st.metric(
        "🟡 Partially Received POs",
        partial_count
    )


with summary_col3:

    st.metric(
        "🔴 Not Received POs",
        not_received_count
    )


# ============================================================
# HIGHEST FINANCIAL EXPOSURE
# ============================================================

if highest_outstanding is not None:

    st.write("### 🚨 Highest Financial Exposure")

    st.write(
        f"**PO:** "
        f"{highest_outstanding['po_number']}"
    )

    st.write(
        f"**Material:** "
        f"{highest_outstanding['material_description']}"
    )

    st.write(
        f"**Outstanding Quantity:** "
        f"{highest_outstanding['outstanding_qty']:,.0f}"
    )

    st.write(
        f"**Outstanding Value:** "
        f"₹{highest_outstanding['outstanding_value']:,.2f}"
    )


# ============================================================
# EXCEPTION REPORT
# ============================================================

st.subheader("🚨 Exception Report")

st.write(
    "Purchase Orders requiring reconciliation attention."
)


priority_filter = st.selectbox(
    "Filter by Priority:",
    [
        "All",
        "🔴 High",
        "🟡 Medium",
        "🟢 Low"
    ],
    key="priority_filter"
)


if not exceptions.empty:

    filtered_exceptions = exceptions.copy()

    if priority_filter != "All":

        filtered_exceptions = exceptions[
            exceptions["priority"]
            == priority_filter
        ].copy()


    if not filtered_exceptions.empty:

        st.dataframe(

            filtered_exceptions[
                [
                    "po_number",
                    "material_description",
                    "ordered_qty",
                    "received_qty",
                    "outstanding_qty",
                    "outstanding_value",
                    "status",
                    "priority",
                    "recommended_action"
                ]
            ],

            use_container_width=True
        )


        # ====================================================
        # DOWNLOAD EXCEPTION REPORT
        # ====================================================

        download_data = filtered_exceptions[
            [
                "po_number",
                "material_description",
                "ordered_qty",
                "received_qty",
                "outstanding_qty",
                "ordered_value",
                "outstanding_value",
                "status",
                "priority",
                "recommended_action"
            ]
        ].copy()


        csv_data = download_data.to_csv(
            index=False
        )


        st.download_button(
            label="📥 Download Exception Report",
            data=csv_data,
            file_name="SAP_Exception_Report.csv",
            mime="text/csv"
        )


        st.write(
            f"**Showing "
            f"{len(filtered_exceptions)} "
            f"exception(s)**"
        )


    else:

        st.info(
            f"No exceptions found for priority: "
            f"{priority_filter}"
        )


else:

    st.success(
        "✅ No reconciliation exceptions found."
    )


# ============================================================
# FINANCIAL EXPOSURE BY MATERIAL
# ============================================================

st.subheader("💰 Financial Exposure by Material")

financial_exposure = material_summary[
    [
        "material_description",
        "outstanding_value"
    ]
].copy()


financial_exposure = financial_exposure.sort_values(
    by="outstanding_value",
    ascending=False
)


st.bar_chart(
    financial_exposure,
    x="material_description",
    y="outstanding_value"
)


# ============================================================
# PO RECONCILIATION
# ============================================================

st.subheader("🔎 PO Reconciliation")


st.dataframe(

    reconciliation[
        [
            "po_number",
            "material_description",
            "ordered_qty",
            "received_qty",
            "outstanding_qty",
            "ordered_value",
            "outstanding_value",
            "status"
        ]
    ],

    use_container_width=True
)


# ============================================================
# SEARCH PURCHASE ORDER
# ============================================================

st.subheader("🔍 Search Purchase Order")


po_search = st.text_input(
    "Enter PO Number:",
    placeholder="Example: 450000003"
)


if po_search:

    search_result = reconciliation[
        reconciliation["po_number"]
        .astype(str)
        .str.contains(
            po_search.strip(),
            case=False,
            na=False
        )
    ]


    if not search_result.empty:

        st.write("### 📄 Purchase Order Details")

        st.dataframe(

            search_result[
                [
                    "po_number",
                    "material_description",
                    "ordered_qty",
                    "received_qty",
                    "outstanding_qty",
                    "ordered_value",
                    "outstanding_value",
                    "status"
                ]
            ],

            use_container_width=True
        )

    else:

        st.warning(
            f"No Purchase Order found for: "
            f"{po_search}"
        )


# ============================================================
# MATERIAL RECONCILIATION
# ============================================================

st.subheader("💊 Material Reconciliation")


st.dataframe(
    material_summary,
    use_container_width=True
)


# ============================================================
# SEARCH MATERIAL
# ============================================================

st.subheader("🔍 Search Material")


material_search = st.text_input(
    "Enter Material:",
    placeholder="Example: Azithromycin API"
)


if material_search:

    material_result = material_summary[
        material_summary[
            "material_description"
        ]
        .astype(str)
        .str.contains(
            material_search.strip(),
            case=False,
            na=False
        )
    ]


    if not material_result.empty:

        st.write("### 📄 Material Details")

        st.dataframe(
            material_result[
                [
                    "material_description",
                    "ordered_qty",
                    "received_qty",
                    "outstanding_qty",
                    "ordered_value",
                    "outstanding_value"
                ]
            ],
            use_container_width=True
        )

    else:

        st.warning(
            f"No material found for: "
            f"{material_search}"
        )


# ============================================================
# MATERIAL FILTER
# ============================================================

st.subheader("💊 Material Analysis")


material_list = sorted(
    material_summary[
        "material_description"
    ]
    .dropna()
    .unique()
)


selected_material = st.selectbox(
    "Select Material:",
    material_list,
    key="material_filter"
)


# ============================================================
# SELECTED MATERIAL DETAILS
# ============================================================

selected_material_data = material_summary[
    material_summary[
        "material_description"
    ]
    == selected_material
]


if not selected_material_data.empty:

    selected = selected_material_data.iloc[0]


    material_col1, material_col2, material_col3 = (
        st.columns(3)
    )


    with material_col1:

        st.metric(
            "📦 Ordered Quantity",
            f"{selected['ordered_qty']:,.0f}"
        )


    with material_col2:

        st.metric(
            "📥 Received Quantity",
            f"{selected['received_qty']:,.0f}"
        )


    with material_col3:

        st.metric(
            "⏳ Outstanding Quantity",
            f"{selected['outstanding_qty']:,.0f}"
        )


    material_col4, material_col5, material_col6 = (
        st.columns(3)
    )


    with material_col4:

        st.metric(
            "💰 Ordered Value",
            f"₹{selected['ordered_value']:,.2f}"
        )


    with material_col5:

        st.metric(
            "💰 Outstanding Value",
            f"₹{selected['outstanding_value']:,.2f}"
        )


    with material_col6:

        selected_completion = (

            selected["received_qty"]
            / selected["ordered_qty"]
            * 100

            if selected["ordered_qty"] > 0

            else 0
        )


        st.metric(
            "📊 Completion",
            f"{selected_completion:.2f}%"
        )


# ============================================================
# RELATED PURCHASE ORDERS BY MATERIAL
# ============================================================

st.subheader("📋 Related Purchase Orders")


selected_material_po_data = reconciliation[
    reconciliation[
        "material_description"
    ]
    == selected_material
].copy()


if not selected_material_po_data.empty:

    st.dataframe(

        selected_material_po_data[
            [
                "po_number",
                "material_description",
                "ordered_qty",
                "received_qty",
                "outstanding_qty",
                "ordered_value",
                "outstanding_value",
                "status"
            ]
        ],

        use_container_width=True
    )


else:

    st.info(
        f"No Purchase Orders found for "
        f"{selected_material}."
    )


# ============================================================
# PO DETAIL VIEW
# ============================================================

st.subheader("📄 Purchase Order Detail")


po_list = sorted(
    reconciliation[
        "po_number"
    ]
    .dropna()
    .astype(str)
    .unique()
)


selected_po = st.selectbox(
    "Select Purchase Order:",
    po_list,
    key="po_detail_filter"
)


# ============================================================
# FIND SELECTED PO
# ============================================================

selected_po_data = reconciliation[
    reconciliation[
        "po_number"
    ]
    .astype(str)
    == selected_po
].copy()


if not selected_po_data.empty:

    po_detail = selected_po_data.iloc[0]


    st.write(
        f"### 📋 PO "
        f"{po_detail['po_number']}"
    )


    # --------------------------------------------------------
    # BASIC INFORMATION
    # --------------------------------------------------------

    st.write(
        f"**Material:** "
        f"{po_detail['material_description']}"
    )


    st.write(
        f"**Status:** "
        f"{po_detail['status']}"
    )


    # --------------------------------------------------------
    # QUANTITY KPIs
    # --------------------------------------------------------

    po_col1, po_col2, po_col3 = st.columns(3)


    with po_col1:

        st.metric(
            "📦 Ordered Quantity",
            f"{po_detail['ordered_qty']:,.0f}"
        )


    with po_col2:

        st.metric(
            "📥 Received Quantity",
            f"{po_detail['received_qty']:,.0f}"
        )


    with po_col3:

        st.metric(
            "⏳ Outstanding Quantity",
            f"{po_detail['outstanding_qty']:,.0f}"
        )


    # --------------------------------------------------------
    # FINANCIAL KPIs
    # --------------------------------------------------------

    po_col4, po_col5 = st.columns(2)


    with po_col4:

        st.metric(
            "💰 PO Value",
            f"₹{po_detail['ordered_value']:,.2f}"
        )


    with po_col5:

        st.metric(
            "💰 Outstanding Value",
            f"₹{po_detail['outstanding_value']:,.2f}"
        )


    # ========================================================
    # PRIORITY AND RECOMMENDATION
    # ========================================================

    st.write("### 🚨 Exception Analysis")


    po_exception = exceptions[
        exceptions[
            "po_number"
        ]
        .astype(str)
        == selected_po
    ]


    if not po_exception.empty:

        po_exception_row = po_exception.iloc[0]


        st.write(
            f"**Priority:** "
            f"{po_exception_row['priority']}"
        )


        st.write(
            "**Recommended Action:**"
        )


        st.info(
            po_exception_row[
                "recommended_action"
            ]
        )


    else:

        st.success(
            "✅ This Purchase Order has no "
            "outstanding reconciliation exception."
        )


# ============================================================
# CHAT / QUESTION SECTION
# ============================================================

st.subheader("💬 Ask a Question")


question = st.text_input(
    "Ask about your Purchase Orders:",
    placeholder=(
        "Example: Which POs have pending quantities?"
    )
)


if question:

    question_lower = (
        question
        .lower()
        .strip()
    )


    # ========================================================
    # PENDING POs
    # ========================================================

    if (
        "pending" in question_lower
        or "open po" in question_lower
        or "open purchase order" in question_lower
    ):

        pending = reconciliation[
            reconciliation[
                "outstanding_qty"
            ] > 0
        ]


        st.write(
            "### 📋 Pending Purchase Orders"
        )


        st.dataframe(

            pending[
                [
                    "po_number",
                    "material_description",
                    "outstanding_qty",
                    "outstanding_value"
                ]
            ],

            use_container_width=True
        )


    # ========================================================
    # HIGHEST OUTSTANDING MATERIAL VALUE
    # ========================================================

    elif (
        "material" in question_lower
        and "highest" in question_lower
        and "outstanding value"
        in question_lower
    ):

        highest_material = material_summary.loc[
            material_summary[
                "outstanding_value"
            ].idxmax()
        ]


        st.write(
            "### 🔴 Highest Outstanding Material"
        )


        st.metric(
            "Material",
            highest_material[
                "material_description"
            ]
        )


        st.write(
            f"**Outstanding Quantity:** "
            f"{highest_material['outstanding_qty']:,.0f}"
        )


        st.write(
            f"**Outstanding Value:** "
            f"₹{highest_material['outstanding_value']:,.2f}"
        )


    # ========================================================
    # HIGHEST OUTSTANDING MATERIAL QUANTITY
    # ========================================================

    elif (
        "material" in question_lower
        and "highest" in question_lower
        and "outstanding quantity"
        in question_lower
    ):

        highest_material_qty = material_summary.loc[
            material_summary[
                "outstanding_qty"
            ].idxmax()
        ]


        st.write(
            "### 📦 Highest Outstanding Material Quantity"
        )


        st.metric(
            "Material",
            highest_material_qty[
                "material_description"
            ]
        )


        st.write(
            f"**Outstanding Quantity:** "
            f"{highest_material_qty['outstanding_qty']:,.0f}"
        )


        st.write(
            f"**Outstanding Value:** "
            f"₹{highest_material_qty['outstanding_value']:,.2f}"
        )


    # ========================================================
    # PARTIALLY RECEIVED POs
    # ========================================================

    elif "partially received" in question_lower:

        partial = reconciliation[
            reconciliation[
                "status"
            ]
            == "🟡 Partially Received"
        ]


        st.write(
            "### 🟡 Partially Received Purchase Orders"
        )


        st.dataframe(

            partial[
                [
                    "po_number",
                    "material_description",
                    "ordered_qty",
                    "received_qty",
                    "outstanding_qty",
                    "outstanding_value"
                ]
            ],

            use_container_width=True
        )


    # ========================================================
    # NOT RECEIVED POs
    # ========================================================

    elif (
        "not received" in question_lower
        or "not yet received"
        in question_lower
        or "zero received"
        in question_lower
    ):

        not_received = reconciliation[
            reconciliation[
                "status"
            ]
            == "🔴 Not Received"
        ]


        st.write(
            "### 🔴 Not Received Purchase Orders"
        )


        st.dataframe(

            not_received[
                [
                    "po_number",
                    "material_description",
                    "ordered_qty",
                    "received_qty",
                    "outstanding_qty",
                    "outstanding_value"
                ]
            ],

            use_container_width=True
        )


    # ========================================================
    # COMPLETED POs
    # ========================================================

    elif (
        "completely received"
        in question_lower
        or "fully received"
        in question_lower
        or "received completely"
        in question_lower
        or "completed po"
        in question_lower
    ):

        received = reconciliation[
            reconciliation[
                "outstanding_qty"
            ] <= 0
        ]


        st.write(
            "### ✅ Completely Received Purchase Orders"
        )


        st.dataframe(

            received[
                [
                    "po_number",
                    "material_description",
                    "ordered_qty",
                    "received_qty"
                ]
            ],

            use_container_width=True
        )


    # ========================================================
    # TOTAL OUTSTANDING QUANTITY
    # ========================================================

    elif (
        "total outstanding quantity"
        in question_lower
        or "total pending quantity"
        in question_lower
    ):

        st.write(
            "### ⏳ Total Outstanding Quantity"
        )


        st.metric(
            "Outstanding Quantity",
            f"{total_outstanding_qty:,.0f}"
        )


    # ========================================================
    # TOTAL OUTSTANDING VALUE
    # ========================================================

    elif (
        "total outstanding value"
        in question_lower
        or "total pending value"
        in question_lower
    ):

        st.write(
            "### 💰 Total Outstanding Value"
        )


        st.metric(
            "Outstanding Value",
            f"₹{total_outstanding_value:,.2f}"
        )


    # ========================================================
    # HIGHEST OUTSTANDING PO
    # ========================================================

    elif (
        "highest outstanding value"
        in question_lower
        or "largest outstanding value"
        in question_lower
        or "highest pending value"
        in question_lower
    ):

        highest = reconciliation.loc[
            reconciliation[
                "outstanding_value"
            ].idxmax()
        ]


        st.write(
            "### 🔴 Highest Outstanding PO"
        )


        st.metric(
            "PO Number",
            highest["po_number"]
        )


        st.write(
            f"**Material:** "
            f"{highest['material_description']}"
        )


        st.write(
            f"**Outstanding Quantity:** "
            f"{highest['outstanding_qty']:,.0f}"
        )


        st.write(
            f"**Outstanding Value:** "
            f"₹{highest['outstanding_value']:,.2f}"
        )


    # ========================================================
    # PO STATUS
    # ========================================================

    elif (
        "status" in question_lower
        and "po" in question_lower
    ):

        st.write(
            "### 📊 PO Status Summary"
        )


        status_summary = pd.DataFrame({

            "Status": [
                "Completed",
                "Partially Received",
                "Not Received"
            ],

            "PO Count": [
                completed_count,
                partial_count,
                not_received_count
            ]
        })


        st.dataframe(
            status_summary,
            use_container_width=True
        )


    # ========================================================
    # UNKNOWN QUESTION
    # ========================================================

    else:

        st.info(
            "I can currently answer questions about "
            "pending POs, completed POs, partially received POs, "
            "not received POs, outstanding quantity, "
            "outstanding value, highest outstanding PO, "
            "and material analysis."
        )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "SAP Reconciliation Copilot | "
    "Purchase Order • Goods Receipt • "
    "Financial Reconciliation • Exception Analysis"
)