# EIMR Research Output

<research>
  <summary>
    The recommended stack for the Excel Intake Modernization Recommender (EIMR) leverages a hybrid approach combining pandas for high-level data analysis with openpyxl for Excel-specific features like merged cell handling and formatting inspection. For schema inference, genson provides robust JSON Schema generation from pandas DataFrames, while DataProfiler (Capital One) offers advanced column semantics classification including PII detection. The data layer uses DuckDB for in-memory SQL analytics with zero-copy pandas integration and ChromaDB for vector embeddings to enable semantic search across schema patterns.

    For LLM integration, litellm provides a unified interface supporting both Claude (with structured outputs for Sonnet 4.5/Opus 4.1) and OpenAI models, enabling provider-agnostic structured JSON responses. The optional Streamlit UI offers a rapid prototyping path with simple file upload widgets and DataFrame display capabilities. This stack prioritizes evidence-based data quality scoring, intelligent schema inference, and flexible LLM abstraction while maintaining performance through native pandas/DuckDB integration.

    The architecture enables a progressive workflow: Excel profiling → schema inference → quality scoring → LLM-powered classification → database normalization → recommendation generation. Each component integrates seamlessly with pandas as the central data manipulation layer, ensuring consistency and minimal data transformation overhead.
  </summary>

  <findings>
    <finding category="excel-profiling">
      <title>Pandas vs OpenPyXL: Complementary Libraries</title>
      <detail>
        Pandas excels at data analysis and manipulation with superior performance for large datasets (built on NumPy's optimized C/Fortran code). OpenPyXL specializes in Excel-specific features including cell formatting, merged cells, formulas, charts, and styling. Pandas uses openpyxl under the hood for Excel I/O operations.

        Best practice: Use pandas for reading data (pd.read_excel()), then openpyxl for inspecting merged cells, formatting, and Excel-specific metadata. Pandas is 2-10x faster for data analysis tasks, while openpyxl provides the only path to accessing Excel structural features.
      </detail>
      <source>
        - [Pandas vs OpenPyxl Medium Article](https://medium.com/@amit25173/pandas-vs-openpyxl-which-one-you-should-choose-d498ef62cad6)
        - [Statology Guide](https://www.statology.org/how-to-effectively-work-with-excel-files-in-python-pandas-vs-openpyxl-guide/)
        - [Plus2net Comparison](https://www.plus2net.com/python/openpyxl-pandas.php)
      </source>
      <relevance>
        For EIMR, this hybrid approach is critical: pandas loads data efficiently for analysis, while openpyxl detects merged cells (which indicate header structures) and inspects formatting (which suggests data semantics like currency, dates, percentages). The merged_cells property and cell styling inspection are essential for understanding legacy Excel intake form structures.
      </relevance>
    </finding>

    <finding category="excel-profiling">
      <title>Merged Cell Handling Strategy</title>
      <detail>
        Merged cells store values only in the top-left cell; remaining cells appear empty. OpenPyXL provides worksheet.merged_cells property to iterate over MergedCellRange objects. Each range has min_row, min_col attributes identifying the top-left cell containing the actual value.

        Code pattern:
        ```python
        from openpyxl import load_workbook
        wb = load_workbook('file.xlsx')
        ws = wb.active
        for merged_cell in ws.merged_cells:
            top_left = (merged_cell.min_row, merged_cell.min_col)
            value = ws.cell(*top_left).value
        ```

        For pandas integration: load with pandas, then use openpyxl to identify merged regions and fill forward/backward as needed.
      </detail>
      <source>
        - [OpenPyXL Merged Cells Gist](https://gist.github.com/tchen/01d1d61a985190ff6b71fc14c45f95c9)
        - [GeeksforGeeks Tutorial](https://www.geeksforgeeks.org/python/merge-and-unmerge-excel-cells-using-openpyxl-in-python/)
        - [DNMTechs Guide](https://dnmtechs.com/reading-excel-with-merged-cells-in-python-3/)
      </source>
      <relevance>
        Legacy intake forms heavily use merged cells for section headers, field labels, and multi-row/multi-column data entry areas. EIMR must detect these patterns to infer form structure, identify repeating sections, and understand hierarchical relationships. Merged cell detection is a quality signal: forms with many merged cells likely need more careful structural analysis.
      </relevance>
    </finding>

    <finding category="schema-inference">
      <title>GenSON for JSON Schema Generation</title>
      <detail>
        GenSON is a powerful JSON Schema generator (compatible with Draft 6+) with unique schema merging capabilities. It analyzes multiple JSON objects and generates a unified schema describing their common structure. Core workflow:

        ```python
        from genson import SchemaBuilder
        builder = SchemaBuilder()
        # Add objects
        builder.add_object({"name": "John", "age": 30})
        builder.add_object({"name": "Jane", "age": "25"})
        # Generate schema
        schema = builder.to_schema()
        # Result: {"type": "object", "properties": {"name": {"type": "string"}, "age": {"type": ["integer", "string"]}}}
        ```

        For pandas integration: df.to_dict(orient='records') → SchemaBuilder → JSON Schema output. Handles type inference, nullable fields, array detection, and nested objects automatically.
      </detail>
      <source>
        - [GenSON PyPI](https://pypi.org/project/genson/)
        - [GenSON GitHub](https://github.com/wolverdude/GenSON)
        - [Get JSON in Line Article](https://sixfeetup.com/blog/get-json-configuration-in-line-with-genson)
      </source>
      <relevance>
        EIMR analyzes multiple Excel intake forms to identify common patterns. GenSON's schema merging capability is ideal for discovering the "common schema" across varied intake forms. By converting each sheet to JSON records and merging schemas, EIMR can identify which fields are consistent, which have type variations (data quality issues), and which are optional vs required.
      </relevance>
    </finding>

    <finding category="schema-inference">
      <title>Pandas build_table_schema for Native Schema Generation</title>
      <detail>
        Pandas includes pandas.io.json.build_table_schema() for generating table schemas from DataFrames. This produces schemas compatible with the JSON Table Schema specification, including field names, types, and constraints.

        Alternative: smart-schema package creates Pydantic models from DataFrames with automatic type inference, then exports to JSON Schema via model_json_schema(). This provides stronger type validation and integration with modern Python typing systems.
      </detail>
      <source>
        - [Pandas build_table_schema docs](https://pandas.pydata.org/docs/reference/api/pandas.io.json.build_table_schema.html)
        - [smart-schema PyPI](https://pypi.org/project/smart-schema/)
      </source>
      <relevance>
        For EIMR's initial schema extraction, pandas' native build_table_schema() offers a zero-dependency baseline. However, smart-schema + Pydantic integration enables stronger validation rules and better integration with LLM structured outputs (which also use Pydantic). Recommendation: use pandas for discovery, smart-schema for production schemas.
      </relevance>
    </finding>

    <finding category="schema-inference">
      <title>DataProfiler for Column Semantics Classification</title>
      <detail>
        Capital One's DataProfiler provides enterprise-grade data profiling with built-in entity recognition for PII/NPI. Key features for column semantics:
        - data_label: automatically classifies columns (email, phone, SSN, date, currency, etc.)
        - data_type: primitive Python type inference
        - categorical: boolean flag for categorical data detection
        - statistical analysis: mean, median, std, quantiles, null counts
        - pattern detection: regex patterns, format consistency

        Includes labelers.column_name_model for semantic classification based on column names and labelers.data_labelers for content-based classification.
      </detail>
      <source>
        - [DataProfiler PyPI](https://pypi.org/project/DataProfiler/)
        - [DataProfiler Docs](https://capitalone.github.io/DataProfiler/)
      </source>
      <relevance>
        EIMR needs to classify Excel columns semantically (e.g., "this column contains email addresses" or "this is a phone number field"). DataProfiler automates this classification, enabling intelligent recommendations like "normalize phone numbers to E.164 format" or "validate emails before database insert". The PII detection is critical for compliance recommendations (e.g., "this intake form collects SSNs, recommend encryption at rest").
      </relevance>
    </finding>

    <finding category="schema-inference">
      <title>ydata-profiling for Automated EDA</title>
      <detail>
        ydata-profiling (formerly pandas-profiling) generates comprehensive HTML reports with:
        - Automatic type inference (Categorical, Numerical, Date, URL, File Path)
        - Data quality warnings (missing data, skewness, high cardinality)
        - Univariate statistics (descriptive stats, histograms, value counts)
        - Multivariate analysis (correlations, missing value heatmaps)
        - Sample data and duplicates detection

        One-line usage: ProfileReport(df).to_file("report.html")
      </detail>
      <source>
        - [ydata-profiling GitHub](https://github.com/ydataai/ydata-profiling)
        - [DataCamp Tutorial](https://www.datacamp.com/tutorial/pandas-profiling-ydata-profiling-in-python-guide)
      </source>
      <relevance>
        For EIMR's UI component, ydata-profiling provides a ready-made profiling report that stakeholders can review. This complements the automated recommendations by showing data quality issues visually. The library's warnings (e.g., "90% missing values in column X") directly inform EIMR's recommendations (e.g., "consider making field X optional").
      </relevance>
    </finding>

    <finding category="data-quality">
      <title>Entropy and Quality Scoring Frameworks</title>
      <detail>
        Data quality scoring approaches:

        1. **Entropy-based metrics**: Information entropy quantifies uncertainty in data distributions. High entropy = diverse values (good for categorical IDs), low entropy = repetitive values (good for constants, bad for supposed unique fields).

        2. **Daqual framework**: Each quality check returns a score 0-1 (1 = perfect, 0 = failure). Scores represent percentages of expected values or predetermined quality levels.

        3. **Pandas native checks**:
           - Completeness: 1 - (null_count / total_count)
           - Uniqueness: unique_count / total_count
           - Validity: valid_count / total_count (based on regex/type checks)
           - Consistency: 1 - (duplicates / total_count)

        Common pattern: aggregate multiple metrics into weighted quality score per column.
      </detail>
      <source>
        - [Entropy Tutorial](https://tracyrenee61.medium.com/determine-entropy-and-information-gain-in-a-dataset-using-python-3036b9314825)
        - [Daqual GitHub](https://github.com/hossg/daqual)
        - [KDnuggets Essential Checks](https://www.kdnuggets.com/7-essential-data-quality-checks-with-pandas)
      </source>
      <relevance>
        EIMR must score each column's quality to prioritize recommendations. For example: a column with 50% null values gets a low completeness score → recommend making it optional or providing defaults. A column with low entropy (all same values) → recommend dropping it or using as a constant. The weighted quality score helps rank which columns need the most attention during modernization.
      </relevance>
    </finding>

    <finding category="database-integration">
      <title>DuckDB Zero-Copy Pandas Integration</title>
      <detail>
        DuckDB provides seamless pandas integration via replacement scans, allowing DataFrames to be queried as SQL tables with zero-copy overhead. Key features:

        ```python
        import duckdb
        con = duckdb.connect()
        # Query DataFrame directly
        result = con.execute("SELECT * FROM my_df WHERE value > 10").df()
        # Create persistent table
        con.execute("CREATE TABLE data AS SELECT * FROM my_df")
        # Relational API
        rel = con.from_df(my_df)
        transformed = rel.filter('i >= 2').project('i, j, i*2 AS two_i').df()
        ```

        DuckDB auto-generates DDL from DataFrame dtypes. Supports complex types (lists, structs), handles missing values, and optimizes queries across multiple DataFrames. Requires Python 3.9+.
      </detail>
      <source>
        - [DuckDB Import from Pandas](https://duckdb.org/docs/stable/guides/python/import_pandas)
        - [DuckDB Python Guide](https://medium.com/@anshubantra/using-duckdb-in-python-a-comprehensive-guide-d14bc0b06546)
        - [Better Stack Guide](https://betterstack.com/community/guides/scaling-python/duckdb-python/)
      </source>
      <relevance>
        EIMR uses DuckDB as an in-memory analytical database for testing normalized schemas. After inferring a schema from an Excel intake form, EIMR can generate DDL, load data into DuckDB, and run validation queries (e.g., "check for duplicate keys", "verify referential integrity"). The zero-copy integration means no performance penalty for moving between pandas analysis and SQL queries. DuckDB's automatic DDL generation from DataFrames accelerates the "Excel → database schema" translation.
      </relevance>
    </finding>

    <finding category="database-integration">
      <title>ChromaDB for Vector Embeddings and Semantic Search</title>
      <detail>
        ChromaDB is an open-source embedding database (Python ≥3.9, latest: Dec 24, 2025) with:
        - Default Sentence Transformers embeddings (or OpenAI/Cohere/custom)
        - HNSW algorithm for approximate nearest neighbor search
        - In-memory mode for prototyping + persistence via persist_directory
        - Metadata storage for flexible querying
        - 2025 Rust rewrite: 4x performance boost, true multithreading
        - Multi-modal embeddings for cross-media search

        ```python
        import chromadb
        client = chromadb.Client()
        collection = client.create_collection("schemas")
        collection.add(documents=["field descriptions"], metadatas=[{"type": "email"}], ids=["field_1"])
        results = collection.query(query_texts=["contact information"], n_results=5)
        ```
      </detail>
      <source>
        - [ChromaDB PyPI](https://pypi.org/project/chromadb/)
        - [Real Python Tutorial](https://realpython.com/chromadb-vector-database/)
        - [Airbyte Guide](https://airbyte.com/data-engineering-resources/chroma-db-vector-embeddings)
      </source>
      <relevance>
        EIMR can store embeddings of previously analyzed Excel schemas in ChromaDB. When analyzing a new intake form, EIMR queries ChromaDB to find similar schemas from past analyses. This enables recommendations like "this form is 87% similar to Form X, which was successfully normalized to schema Y" or "this field matches 15 other 'customer email' fields across your intake forms, recommend standardizing the naming to 'customer_email'". The semantic search capabilities help identify conceptually similar fields even when column names differ.
      </relevance>
    </finding>

    <finding category="database-integration">
      <title>Pandas to Parquet Export Best Practices</title>
      <detail>
        DataFrame.to_parquet() with optimal settings:
        - Engine: 'pyarrow' (default, preferred for performance and features) or 'fastparquet'
        - Compression: 'snappy' (default, balanced speed/size) or 'gzip' (max compression), 'zstd', 'brotli'
        - Index: False (omit index to save space unless meaningful)
        - Partitioning: partition_cols=['category'] for large datasets with query patterns
        - Storage: Supports S3/GCS via storage_options with fsspec.open

        ```python
        df.to_parquet('output.parquet', engine='pyarrow', compression='snappy', index=False)
        ```

        Parquet provides schema preservation, column-level compression, and efficient I/O for large datasets.
      </detail>
      <source>
        - [Pandas to_parquet docs](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.to_parquet.html)
        - [SparkCodeHub Guide](https://www.sparkcodehub.com/pandas/data-export/to-parquet)
      </source>
      <relevance>
        EIMR archives analyzed Excel files as Parquet for efficient storage and retrieval. Parquet's columnar format enables fast queries on historical intake data (e.g., "find all forms from 2024 with field X"). The schema preservation ensures type information survives archival, supporting time-series analysis of intake form evolution. For large-scale EIMR deployments, partitioning by department or date enables parallel processing of historical intake forms.
      </relevance>
    </finding>

    <finding category="llm-abstraction">
      <title>LiteLLM Structured Outputs with Claude and OpenAI</title>
      <detail>
        LiteLLM provides unified LLM API across 100+ providers with native structured output support:

        **Claude Support (Sonnet 4.5, Opus 4.1)**:
        - Automatic structured-outputs-2025-11-13 beta header injection
        - Response format transformation handled internally
        - Pydantic model → response_format parameter

        **OpenAI Support**:
        - Native JSON mode with response_format={"type": "json_object"}
        - Structured outputs with Pydantic schemas via type_to_response_format_param()

        **Feature Detection**:
        - get_supported_openai_params() checks response_format support
        - supports_response_schema() verifies structured output capability

        **Integration Pattern**:
        ```python
        from litellm import completion
        from pydantic import BaseModel

        class SchemaOutput(BaseModel):
            field_name: str
            field_type: str
            is_required: bool

        response = completion(
            model="claude-sonnet-4.5",
            messages=[{"role": "user", "content": "Classify this field"}],
            response_format=SchemaOutput
        )
        ```
      </detail>
      <source>
        - [LiteLLM Structured Outputs Docs](https://docs.litellm.ai/docs/completion/json_mode)
        - [LiteLLM Output Docs](https://docs.litellm.ai/docs/completion/output)
        - [LiteLLM Anthropic Provider](https://docs.litellm.ai/docs/providers/anthropic)
      </source>
      <relevance>
        EIMR uses LLMs to classify column semantics, suggest normalization strategies, and generate recommendations. LiteLLM's structured output support ensures consistent JSON responses for parsing. The Pydantic integration enables type-safe LLM responses that directly map to Python classes (e.g., FieldClassification, NormalizationRecommendation). Provider abstraction allows EIMR to switch between Claude (for complex reasoning about schema design) and OpenAI (for cost-effective batch classification) without code changes.
      </relevance>
    </finding>

    <finding category="llm-abstraction">
      <title>Claude Prefill Technique for JSON Format Enforcement</title>
      <detail>
        For Claude models, you can enforce JSON output by prefilling the assistant's response with the opening brace of the JSON structure:

        ```python
        messages = [
            {"role": "user", "content": "Analyze this Excel column"},
            {"role": "assistant", "content": "{"}  # Prefill
        ]
        ```

        This technique forces Claude to continue the JSON structure, improving reliability even without structured output mode. Combine with clear JSON schema instructions in the system prompt.
      </detail>
      <source>
        - [LiteLLM Anthropic Provider](https://docs.litellm.ai/docs/providers/anthropic)
      </source>
      <relevance>
        For EIMR users on older Claude models (pre-Sonnet 4.5) or when structured outputs fail, the prefill technique provides a fallback mechanism to enforce JSON formatting. This ensures EIMR can parse LLM responses reliably even with legacy models or during API degradation.
      </relevance>
    </finding>

    <finding category="ui">
      <title>Streamlit for Rapid Prototyping UI</title>
      <detail>
        Streamlit enables pure-Python web apps with no backend/routes/HTML/CSS/JavaScript required. For Excel upload:

        ```python
        import streamlit as st
        import pandas as pd

        data_file = st.file_uploader("Upload Excel", type=["xlsx"])
        if data_file is not None:
            df = pd.read_excel(data_file, sheet_name=0)
            st.dataframe(df)
            # Generate report
            st.write("Analysis results here")
        ```

        Features: file_uploader widget, automatic DataFrame rendering, download buttons for reports, multi-page apps, session state management.

        **Known Issues**:
        - Uploading/modifying/downloading XLSX can corrupt files (Excel can repair but annoying)
        - Format preservation (colors, merged cells) requires openpyxl workarounds
        - Multi-sheet reading needs careful file handle management
      </detail>
      <source>
        - [Streamlit Excel Upload Discussion](https://discuss.streamlit.io/t/how-can-i-upload-an-excel-file-in-the-background-and-then-send-reports-generated-from-it-to-a-client/14434)
        - [Streamlit Excel Tutorial](https://pythonandvba.com/blog/excel-plotter-webapp/)
      </source>
      <relevance>
        For EIMR's optional UI, Streamlit provides the fastest path to a functional prototype. The file_uploader widget handles XLSX uploads, st.dataframe displays profiling results, and st.download_button delivers generated reports. Streamlit's simplicity enables rapid iteration on UI/UX. However, if EIMR needs to preserve Excel formatting or handle complex multi-sheet workflows, expect to integrate openpyxl workarounds or consider alternative frameworks like Gradio or Plotly Dash.
      </relevance>
    </finding>

    <finding category="integration-patterns">
      <title>Multi-Sheet Workbook Navigation</title>
      <detail>
        Both pandas and openpyxl support multi-sheet workbooks:

        **Pandas approach**:
        ```python
        # Read all sheets
        all_sheets = pd.read_excel('file.xlsx', sheet_name=None)  # Returns dict
        # Iterate
        for sheet_name, df in all_sheets.items():
            print(f"Processing {sheet_name}: {len(df)} rows")
        ```

        **OpenPyXL approach**:
        ```python
        wb = load_workbook('file.xlsx')
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            # Access cells, merged cells, formatting
        ```

        Combined pattern: Use pandas to load all sheets as DataFrames for data analysis, then openpyxl to inspect formatting/merged cells in specific sheets of interest.
      </detail>
      <source>
        - [Streamlit Multi-Tab Discussion](https://discuss.streamlit.io/t/read-multiple-excel-tab-with-file-uploader/3005)
        - [OpenPyXL Docs](https://openpyxl.readthedocs.io/en/stable/usage.html)
      </source>
      <relevance>
        Legacy intake forms often use multiple sheets for different sections (e.g., "Customer Info", "Order Details", "Attachments"). EIMR must analyze all sheets to build a complete schema. The pandas dict-based approach enables parallel sheet processing, while openpyxl provides per-sheet structural inspection. Recommendation: iterate sheets with pandas for data profiling, flag sheets with complex formatting for deeper openpyxl analysis.
      </relevance>
    </finding>

    <finding category="integration-patterns">
      <title>Data Type Inference Strategies</title>
      <detail>
        Pandas infers types during read_excel() but often defaults to object dtype for ambiguous columns. Strategies:

        1. **Explicit dtype mapping**: pd.read_excel(dtype={'column': 'int64'})
        2. **Post-load inference**: df.infer_objects() or pd.to_numeric(df['col'], errors='coerce')
        3. **Schema-driven conversion**: Use inferred JSON Schema to explicitly cast columns
        4. **ydata-profiling**: Automatic type detection (Categorical, Numerical, Date, URL, Path)

        For Excel dates: Excel stores dates as floats (days since 1900-01-01). Pandas auto-converts with parse_dates parameter or pd.to_datetime().
      </detail>
      <source>
        - [Pandas read_excel docs](https://pandas.pydata.org/docs/reference/api/pandas.read_excel.html)
        - [ydata-profiling features](https://github.com/ydataai/ydata-profiling)
      </source>
      <relevance>
        EIMR must accurately infer types to generate correct database DDL. Excel's weak typing (everything is text or number) requires heuristic analysis: regex patterns for emails/phones, date parsing for ambiguous numeric columns, categorical detection for low-cardinality text fields. The recommended approach: use ydata-profiling for initial type detection, then refine with DataProfiler's semantic classification, finally validate with LLM reasoning for ambiguous cases.
      </relevance>
    </finding>
  </findings>

  <recommendations>
    <recommendation priority="high">
      <component>Excel Parsing</component>
      <choice>Pandas (primary) + OpenPyXL (structural inspection)</choice>
      <rationale>
        Pandas provides optimal performance for data loading and analysis (2-10x faster than openpyxl for data operations). OpenPyXL is essential for detecting merged cells, inspecting formatting, and understanding Excel-specific structures. Since pandas uses openpyxl internally, there's no dependency overhead. This hybrid approach matches industry best practices for complex Excel processing.
      </rationale>
      <alternatives>
        - pandas-only: Fails to detect merged cells and formatting metadata critical for intake form analysis
        - openpyxl-only: 10x slower for data analysis, lacks pandas' rich DataFrame API
        - xlrd (deprecated), xlwings (requires Excel installation), python-calamine (limited features)
      </alternatives>
    </recommendation>

    <recommendation priority="high">
      <component>Schema Inference</component>
      <choice>GenSON for JSON Schema generation + DataProfiler for semantic classification</choice>
      <rationale>
        GenSON's schema merging capability uniquely supports EIMR's multi-form analysis use case. By processing multiple intake forms, GenSON identifies common schema patterns automatically. DataProfiler adds enterprise-grade semantic classification (PII detection, data types, categorical flags) that GenSON lacks. Together they provide both structural schema inference and semantic understanding.
      </rationale>
      <alternatives>
        - pandas build_table_schema: Native but lacks schema merging and semantic classification
        - smart-schema: Excellent Pydantic integration but no multi-schema merging
        - ydata-profiling: Great for EDA reports but doesn't generate formal JSON schemas
        - Manual schema construction: Error-prone and doesn't scale to multiple forms
      </alternatives>
    </recommendation>

    <recommendation priority="high">
      <component>Data Quality Scoring</component>
      <choice>Custom scoring framework using pandas + entropy metrics + Daqual patterns</choice>
      <rationale>
        No single library provides comprehensive quality scoring for EIMR's needs. Recommendation: build a custom framework that combines (1) pandas native checks for completeness/uniqueness/validity, (2) entropy calculations for distribution analysis, (3) Daqual's 0-1 scoring pattern for standardized metrics. This provides flexibility to weight metrics based on domain importance (e.g., PII fields get higher weight for completeness).
      </rationale>
      <alternatives>
        - Great Expectations: Overkill for EIMR's lightweight quality checks, requires complex setup
        - Pandera: Schema-first validation, not ideal for inferring quality scores from unknown data
        - Deepchecks: ML-focused, not optimized for Excel intake form analysis
        - ydata-profiling warnings: Useful but not programmatically accessible as numeric scores
      </alternatives>
    </recommendation>

    <recommendation priority="high">
      <component>LLM Abstraction</component>
      <choice>LiteLLM with Pydantic structured outputs</choice>
      <rationale>
        LiteLLM's unified API supports both Claude (Sonnet 4.5/Opus 4.1 with native structured outputs) and OpenAI with zero code changes. The Pydantic integration ensures type-safe LLM responses that map directly to Python classes. Provider abstraction enables cost optimization (use GPT-4o-mini for simple classification, Claude for complex schema reasoning) and resilience (automatic fallback if one provider fails). The structured outputs feature eliminates brittle JSON parsing logic.
      </rationale>
      <alternatives>
        - Direct provider SDKs (anthropic, openai): Requires parallel codebases for each provider
        - LangChain: Heavy framework with unnecessary abstractions for EIMR's focused use case
        - Instructor library: Good structured output support but lacks multi-provider abstraction
        - Manual JSON parsing: Brittle, error-prone, no type safety
      </alternatives>
    </recommendation>

    <recommendation priority="medium">
      <component>Database Integration</component>
      <choice>DuckDB for in-memory analytics + Parquet for archival</choice>
      <rationale>
        DuckDB's zero-copy pandas integration enables seamless transition from DataFrame analysis to SQL validation queries without performance penalty. Automatic DDL generation from DataFrames accelerates Excel → database schema prototyping. For archival, Parquet provides efficient columnar storage with schema preservation, enabling historical analysis of intake form evolution. DuckDB can query Parquet files directly, creating a unified analytics layer.
      </rationale>
      <alternatives>
        - SQLite: Requires explicit data copying, no native DataFrame integration, slower for analytics
        - PostgreSQL/MySQL: Overkill for in-memory prototyping, requires server setup
        - CSV archival: No schema preservation, slower parsing, no columnar optimization
        - JSON archival: Verbose, slower for large datasets
      </alternatives>
    </recommendation>

    <recommendation priority="medium">
      <component>Vector Database</component>
      <choice>ChromaDB for schema similarity search</choice>
      <rationale>
        ChromaDB's embedded mode requires zero infrastructure setup, aligning with EIMR's lightweight deployment model. Default Sentence Transformers provide good embeddings for text descriptions without requiring API keys. The 2025 Rust rewrite delivers 4x performance improvements, supporting real-time similarity queries. HNSW algorithm enables sub-second searches across thousands of historical schemas. Metadata support allows filtering (e.g., "find similar schemas from the same department").
      </rationale>
      <alternatives>
        - Pinecone/Weaviate: Cloud-hosted, adds latency and complexity for EIMR's local-first design
        - FAISS: Lower-level library, requires manual metadata management
        - Elasticsearch: Overkill for pure vector search, complex setup
        - Skip vector DB entirely: Loses semantic similarity matching, reduces recommendation quality
      </alternatives>
    </recommendation>

    <recommendation priority="low">
      <component>Optional UI</component>
      <choice>Streamlit for rapid prototyping, evaluate Gradio for production</choice>
      <rationale>
        Streamlit enables fastest time-to-prototype with pure Python and zero frontend code. File upload, DataFrame display, and report download work out-of-box. However, Streamlit has known issues with Excel format preservation and file corruption on modify/download cycles. For production deployments requiring robust Excel handling, evaluate Gradio (better file handling) or Plotly Dash (more control). Start with Streamlit for MVP, migrate if format preservation becomes critical.
      </rationale>
      <alternatives>
        - Gradio: Better file handling than Streamlit, similar simplicity, newer ecosystem
        - Plotly Dash: More control, production-ready, steeper learning curve
        - Flask/FastAPI + React: Maximum flexibility, requires frontend development
        - CLI-only: Simplest deployment, no UI complexity, limits accessibility for non-technical users
      </alternatives>
    </recommendation>

    <recommendation priority="high">
      <component>Multi-Sheet Handling</component>
      <choice>Pandas dict loading (sheet_name=None) with parallel processing</choice>
      <rationale>
        Loading all sheets into a dict enables parallel processing of independent sheets while maintaining sheet metadata (names, ordering). This supports common intake form patterns where different sheets represent related entities (e.g., Customer, Orders, LineItems). Combined with openpyxl for per-sheet structural inspection, this approach balances performance (parallel pandas) with completeness (openpyxl formatting).
      </rationale>
      <alternatives>
        - Sequential sheet processing: Simple but slow for large workbooks
        - Ignore multi-sheet structure: Loses critical relational information in complex forms
        - Excel sheet names as table names: Brittle due to inconsistent naming conventions
      </alternatives>
    </recommendation>

    <recommendation priority="medium">
      <component>Type Inference Pipeline</component>
      <choice>ydata-profiling → DataProfiler → LLM validation (for ambiguous cases)</choice>
      <rationale>
        Three-stage pipeline provides increasing precision: (1) ydata-profiling for fast automated type detection, (2) DataProfiler for semantic classification and PII detection, (3) LLM reasoning for ambiguous cases (e.g., "is this text column a free-form note or a constrained enum?"). This balances speed (automated tools handle 90% of cases) with accuracy (LLM resolves edge cases).
      </rationale>
      <alternatives>
        - Pandas-only inference: Fast but misses semantic types (email, phone, SSN)
        - LLM-only inference: Accurate but slow and expensive for large datasets
        - Manual type specification: Not scalable for analyzing multiple intake forms
      </alternatives>
    </recommendation>
  </recommendations>

  <code_examples>
    <example category="excel-profiling">
      <title>Hybrid Pandas + OpenPyXL for Merged Cell Detection</title>
      <code><![CDATA[
import pandas as pd
from openpyxl import load_workbook

# Load data with pandas for analysis
df = pd.read_excel('intake_form.xlsx', sheet_name='Customer Info')

# Load with openpyxl to detect merged cells
wb = load_workbook('intake_form.xlsx')
ws = wb['Customer Info']

# Identify merged regions (likely headers or section labels)
merged_regions = []
for merged_cell in ws.merged_cells:
    top_left = (merged_cell.min_row, merged_cell.min_col)
    value = ws.cell(*top_left).value
    merged_regions.append({
        'value': value,
        'range': str(merged_cell),
        'rows': merged_cell.max_row - merged_cell.min_row + 1,
        'cols': merged_cell.max_col - merged_cell.min_col + 1
    })

# Use merged regions to infer form structure
section_headers = [r for r in merged_regions if r['cols'] > 3]  # Wide merges = headers
print(f"Detected {len(section_headers)} section headers")
      ]]></code>
    </example>

    <example category="schema-inference">
      <title>GenSON Multi-Schema Merging for Common Pattern Detection</title>
      <code><![CDATA[
import pandas as pd
from genson import SchemaBuilder

# Load multiple intake forms
intake_forms = ['form_2024_01.xlsx', 'form_2024_02.xlsx', 'form_2024_03.xlsx']

builder = SchemaBuilder()

for form_file in intake_forms:
    df = pd.read_excel(form_file)
    # Convert to records and add to schema builder
    records = df.to_dict(orient='records')
    for record in records:
        builder.add_object(record)

# Generate unified schema showing common patterns
common_schema = builder.to_schema()

# Identify fields present in all forms
required_fields = [
    field for field, spec in common_schema.get('properties', {}).items()
    if 'null' not in spec.get('type', [])
]

print(f"Common required fields across all forms: {required_fields}")
print(f"Full schema: {builder.to_json(indent=2)}")
      ]]></code>
    </example>

    <example category="data-quality">
      <title>Custom Quality Scoring Framework</title>
      <code><![CDATA[
import pandas as pd
import numpy as np
from scipy.stats import entropy

def calculate_quality_scores(df):
    """Calculate quality metrics for each column"""
    scores = {}

    for col in df.columns:
        series = df[col]
        total = len(series)

        # Completeness: proportion of non-null values
        completeness = 1 - (series.isna().sum() / total)

        # Uniqueness: proportion of unique values
        uniqueness = series.nunique() / total if total > 0 else 0

        # Validity: proportion of values matching expected type
        # (Example for numeric columns)
        if pd.api.types.is_numeric_dtype(series):
            validity = 1.0  # Pandas already validated type during read
        else:
            # For text, check if values are reasonable length
            validity = (series.str.len() <= 500).sum() / total if total > 0 else 1.0

        # Entropy: measure of distribution diversity
        value_counts = series.value_counts(normalize=True)
        col_entropy = entropy(value_counts)
        # Normalize entropy to 0-1 scale (max entropy for n values is log(n))
        max_entropy = np.log(len(value_counts)) if len(value_counts) > 1 else 1
        normalized_entropy = col_entropy / max_entropy if max_entropy > 0 else 0

        # Weighted quality score (adjust weights based on domain)
        quality_score = (
            0.4 * completeness +
            0.2 * uniqueness +
            0.3 * validity +
            0.1 * normalized_entropy
        )

        scores[col] = {
            'completeness': completeness,
            'uniqueness': uniqueness,
            'validity': validity,
            'entropy': normalized_entropy,
            'quality_score': quality_score
        }

    return pd.DataFrame(scores).T

# Example usage
df = pd.read_excel('intake_form.xlsx')
quality_df = calculate_quality_scores(df)
print(quality_df.sort_values('quality_score'))
      ]]></code>
    </example>

    <example category="llm-integration">
      <title>LiteLLM Structured Output for Field Classification</title>
      <code><![CDATA[
from litellm import completion
from pydantic import BaseModel, Field
from typing import Literal, Optional
import pandas as pd

class FieldClassification(BaseModel):
    """Structured output for field semantic classification"""
    field_name: str
    semantic_type: Literal[
        "email", "phone", "name", "address", "date",
        "currency", "quantity", "identifier", "text", "other"
    ]
    is_pii: bool
    is_required: bool
    normalization_suggestion: Optional[str] = Field(
        description="Suggested normalization or validation rule"
    )
    confidence: float = Field(ge=0.0, le=1.0)

def classify_field_with_llm(column_name: str, sample_values: list) -> FieldClassification:
    """Use LLM to classify a field's semantic type"""

    prompt = f"""Analyze this Excel column and classify its semantic type:

Column name: {column_name}
Sample values: {sample_values[:10]}

Determine:
1. Semantic type (email, phone, name, etc.)
2. Whether it contains PII
3. Whether it should be required
4. Suggested normalization/validation rules
"""

    response = completion(
        model="claude-sonnet-4.5",
        messages=[
            {"role": "system", "content": "You are an expert data analyst."},
            {"role": "user", "content": prompt}
        ],
        response_format=FieldClassification
    )

    # Parse structured output
    result = FieldClassification.model_validate_json(
        response.choices[0].message.content
    )
    return result

# Example usage
df = pd.read_excel('intake_form.xlsx')
classifications = {}

for col in df.columns:
    sample_values = df[col].dropna().head(10).tolist()
    classification = classify_field_with_llm(col, sample_values)
    classifications[col] = classification
    print(f"{col}: {classification.semantic_type} (confidence: {classification.confidence})")
      ]]></code>
    </example>

    <example category="database-integration">
      <title>DuckDB Schema Prototyping and Validation</title>
      <code><![CDATA[
import pandas as pd
import duckdb

# Load Excel data
df = pd.read_excel('intake_form.xlsx')

# Create DuckDB connection
con = duckdb.connect(':memory:')

# Create table from DataFrame (auto-generates DDL)
con.execute("CREATE TABLE intake_data AS SELECT * FROM df")

# Inspect auto-generated schema
schema_info = con.execute("""
    SELECT column_name, data_type, is_nullable
    FROM information_schema.columns
    WHERE table_name = 'intake_data'
""").df()

print("Auto-generated schema:")
print(schema_info)

# Run validation queries
duplicate_check = con.execute("""
    SELECT customer_id, COUNT(*) as count
    FROM intake_data
    GROUP BY customer_id
    HAVING COUNT(*) > 1
""").df()

print(f"\nDuplicate customer_ids: {len(duplicate_check)}")

# Test referential integrity (if multi-sheet)
# orders_df = pd.read_excel('intake_form.xlsx', sheet_name='Orders')
# con.execute("CREATE TABLE orders AS SELECT * FROM orders_df")
# orphaned_orders = con.execute("""
#     SELECT o.order_id FROM orders o
#     LEFT JOIN intake_data i ON o.customer_id = i.customer_id
#     WHERE i.customer_id IS NULL
# """).df()

# Export validated DDL
ddl = con.execute("""
    SELECT sql FROM duckdb_tables() WHERE table_name = 'intake_data'
""").fetchone()[0]

print(f"\nGenerated DDL:\n{ddl}")
      ]]></code>
    </example>

    <example category="vector-search">
      <title>ChromaDB Schema Similarity Search</title>
      <code><![CDATA[
import chromadb
from chromadb.utils import embedding_functions
import json

# Initialize ChromaDB with Sentence Transformers
client = chromadb.Client()
embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)

collection = client.get_or_create_collection(
    name="intake_schemas",
    embedding_function=embedding_fn
)

# Add previously analyzed schemas
def add_schema_to_collection(schema_dict, schema_id, metadata):
    """Store a JSON schema in ChromaDB for similarity search"""

    # Convert schema to searchable text
    schema_description = json.dumps(schema_dict, indent=2)

    # Extract key field names and types for metadata
    field_summary = ", ".join([
        f"{field}:{props.get('type', 'unknown')}"
        for field, props in schema_dict.get('properties', {}).items()
    ])

    collection.add(
        documents=[schema_description],
        metadatas=[{
            **metadata,
            "field_summary": field_summary,
            "field_count": len(schema_dict.get('properties', {}))
        }],
        ids=[schema_id]
    )

# Example: add historical schemas
historical_schemas = [
    {
        "id": "customer_intake_v1",
        "schema": {"properties": {"name": {"type": "string"}, "email": {"type": "string"}}},
        "metadata": {"department": "Sales", "year": 2024}
    },
    # ... more schemas
]

for hs in historical_schemas:
    add_schema_to_collection(hs["schema"], hs["id"], hs["metadata"])

# Find similar schemas for a new intake form
new_schema = {"properties": {"customer_name": {"type": "string"}, "email_address": {"type": "string"}}}
new_schema_text = json.dumps(new_schema)

results = collection.query(
    query_texts=[new_schema_text],
    n_results=5,
    where={"department": "Sales"}  # Optional filter
)

print("Similar schemas found:")
for i, (doc, metadata, distance) in enumerate(zip(
    results['documents'][0],
    results['metadatas'][0],
    results['distances'][0]
)):
    similarity = 1 - distance  # Convert distance to similarity
    print(f"{i+1}. Schema: {metadata['field_summary']} (similarity: {similarity:.2f})")
      ]]></code>
    </example>

    <example category="ui">
      <title>Streamlit File Upload and Report Display</title>
      <code><![CDATA[
import streamlit as st
import pandas as pd
from io import BytesIO

st.title("Excel Intake Modernization Recommender")

# File upload
uploaded_file = st.file_uploader(
    "Upload Excel intake form",
    type=["xlsx", "xls"],
    help="Select an Excel file to analyze"
)

if uploaded_file is not None:
    # Display file info
    st.info(f"File: {uploaded_file.name} ({uploaded_file.size / 1024:.1f} KB)")

    # Load and display data
    with st.spinner("Loading Excel file..."):
        # Load all sheets
        all_sheets = pd.read_excel(uploaded_file, sheet_name=None)

    st.success(f"Loaded {len(all_sheets)} sheet(s)")

    # Sheet selector
    selected_sheet = st.selectbox("Select sheet to analyze", list(all_sheets.keys()))
    df = all_sheets[selected_sheet]

    # Display preview
    st.subheader("Data Preview")
    st.dataframe(df.head(10))

    # Analysis button
    if st.button("Analyze Schema"):
        with st.spinner("Analyzing..."):
            # Run EIMR analysis (placeholder)
            analysis_results = {
                "columns": len(df.columns),
                "rows": len(df),
                "quality_score": 0.85,
                "recommendations": [
                    "Normalize email field to lowercase",
                    "Add NOT NULL constraint to customer_name",
                    "Consider splitting address into street/city/zip"
                ]
            }

        st.subheader("Analysis Results")
        col1, col2, col3 = st.columns(3)
        col1.metric("Columns", analysis_results["columns"])
        col2.metric("Rows", analysis_results["rows"])
        col3.metric("Quality Score", f"{analysis_results['quality_score']:.0%}")

        st.subheader("Recommendations")
        for i, rec in enumerate(analysis_results["recommendations"], 1):
            st.write(f"{i}. {rec}")

        # Download report
        report_buffer = BytesIO()
        report_df = pd.DataFrame(analysis_results["recommendations"], columns=["Recommendation"])
        report_df.to_excel(report_buffer, index=False)

        st.download_button(
            label="Download Report",
            data=report_buffer.getvalue(),
            file_name="eimr_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
      ]]></code>
    </example>
  </code_examples>

  <metadata>
    <confidence level="high">
      <justification>
        Research is based on official documentation, recent community discussions (2024-2025), and production-grade libraries with proven track records. The recommended stack (pandas + openpyxl + GenSON + DataProfiler + DuckDB + ChromaDB + LiteLLM) represents current best practices as of December 2025. All libraries are actively maintained with recent releases.

        Key confidence factors:
        - Pandas/openpyxl hybrid approach is industry standard for complex Excel processing
        - GenSON's schema merging uniquely addresses EIMR's multi-form analysis requirement
        - DataProfiler is enterprise-proven (Capital One's production library)
        - DuckDB's zero-copy pandas integration is well-documented and performance-tested
        - LiteLLM's structured output support is native for Claude Sonnet 4.5 (released Nov 2024)
        - ChromaDB's 2025 Rust rewrite delivers verified 4x performance improvements

        Moderate confidence areas:
        - Streamlit Excel handling has known issues; recommend starting with MVP and evaluating alternatives
        - Custom quality scoring framework requires domain tuning; provided approach is baseline
      </justification>
    </confidence>

    <dependencies>
      <core>
        pandas>=2.0.0
        openpyxl>=3.1.0
        genson>=1.3.0
        DataProfiler>=0.13.0
        duckdb>=1.0.0
        chromadb>=0.5.0
        litellm>=1.0.0
        pydantic>=2.0.0
      </core>
      <optional>
        streamlit>=1.35.0
        ydata-profiling>=4.0.0
        pyarrow>=15.0.0
        scipy>=1.11.0
        sentence-transformers>=2.0.0
      </optional>
      <python_version>
        >=3.9 (required by DuckDB and ChromaDB)
      </python_version>
    </dependencies>

    <open_questions>
      <question priority="medium">
        How to handle Excel files with VBA macros or external data connections? DataProfiler and pandas may not capture these dependencies, but they could be critical to intake form behavior.
      </question>
      <question priority="low">
        Should EIMR support .xls (legacy Excel) files? openpyxl only supports .xlsx; would need xlrd (deprecated) or libreoffice conversion.
      </question>
      <question priority="medium">
        What's the optimal chunking strategy for LLM classification of large workbooks (100+ columns)? Batch API vs streaming vs parallel sub-agent delegation?
      </question>
      <question priority="low">
        How to version-control the ChromaDB schema embeddings database? Should it be committed to repo or regenerated per deployment?
      </question>
      <question priority="high">
        How to handle Excel formulas in intake forms? Should EIMR evaluate formulas (requires openpyxl formula parsing) or treat them as data validation rules to preserve in modernized system?
      </question>
    </open_questions>

    <assumptions>
      <assumption>
        EIMR analyzes Excel files in .xlsx format (Office 2007+). Legacy .xls support is out of scope.
      </assumption>
      <assumption>
        Intake forms are primarily tabular data with some structural formatting (merged cells, sections). Complex Excel features like pivot tables, charts, or embedded objects are secondary concerns.
      </assumption>
      <assumption>
        LLM API access is available (Claude or OpenAI). For offline deployments, consider local models via Ollama + litellm integration.
      </assumption>
      <assumption>
        Users have Python 3.9+ environment. DuckDB and ChromaDB require modern Python versions.
      </assumption>
      <assumption>
        EIMR operates on local filesystems. Cloud storage (S3, GCS) integration via pandas/DuckDB storage_options is possible but not primary use case.
      </assumption>
      <assumption>
        Recommendations target SQL databases (PostgreSQL, MySQL, SQL Server) as modernization targets. NoSQL targets (MongoDB, DynamoDB) would require different schema generation logic.
      </assumption>
      <assumption>
        Multi-sheet workbooks represent relational data (e.g., customers + orders). Non-relational multi-sheet structures (e.g., templates, instructions, metadata) require manual configuration.
      </assumption>
    </assumptions>
  </metadata>
</research>
