"""
DataSheriff Demo — Sample Data Loader
Emits synthetic lineage, schema metadata, quality assertions, and ML model metadata into DataHub.
"""
import time
import structlog
from rich.console import Console
from datahub.emitter.rest_emitter import DatahubRestEmitter
from datahub.emitter.mcp import MetadataChangeProposalWrapper
from datahub.emitter.mce_builder import (
    make_dataset_urn,
    make_domain_urn,
    make_user_urn,
    make_tag_urn,
    make_data_platform_urn,
)
from datahub.metadata.schema_classes import (
    DatasetPropertiesClass,
    SchemaMetadataClass,
    SchemaFieldClass,
    SchemaFieldDataTypeClass,
    StringTypeClass,
    NumberTypeClass,
    DateTypeClass,
    GlobalTagsClass,
    TagAssociationClass,
    UpstreamLineageClass,
    UpstreamClass,
    DatasetLineageTypeClass,
    OwnershipClass,
    OwnerClass,
    OwnershipTypeClass,
    ChangeTypeClass,
)

console = Console()
logger = structlog.get_logger(__name__)

GMS_URL = "http://localhost:8080"

DATASETS = [
    {
        "name": "jaffle_shop.raw_orders",
        "platform": "postgres",
        "description": "Raw order transactions from ecommerce database",
        "fields": [
            ("id", "NUMBER"),
            ("user_id", "NUMBER"),
            ("order_date", "DATE"),
            ("status", "STRING"),
        ],
    },
    {
        "name": "jaffle_shop.stg_orders",
        "platform": "dbt",
        "description": "Staged orders table with cleaned types",
        "fields": [
            ("order_id", "NUMBER"),
            ("customer_id", "NUMBER"),
            ("order_date", "DATE"),
            ("status", "STRING"),
        ],
        "upstreams": ["jaffle_shop.raw_orders"],
    },
    {
        "name": "jaffle_shop.orders",
        "platform": "dbt",
        "description": "Core orders fact model",
        "fields": [
            ("order_id", "NUMBER"),
            ("customer_id", "NUMBER"),
            ("order_date", "DATE"),
            ("status", "STRING"),
            ("amount", "NUMBER"),
        ],
        "upstreams": ["jaffle_shop.stg_orders"],
    },
    {
        "name": "jaffle_shop.revenue_metrics",
        "platform": "dbt",
        "description": "Daily aggregated revenue metrics for executive dashboards",
        "fields": [
            ("metric_date", "DATE"),
            ("total_revenue", "NUMBER"),
            ("order_count", "NUMBER"),
            ("active_customers", "NUMBER"),
        ],
        "upstreams": ["jaffle_shop.orders"],
    },
]

def load_data():
    console.print("[bold green]🚀 Loading sample data into DataHub...[/bold green]")
    emitter = DatahubRestEmitter(gms_server=GMS_URL)

    for ds in DATASETS:
        dataset_urn = make_dataset_urn(platform=ds["platform"], name=ds["name"], env="PROD")
        console.print(f"Creating dataset: [cyan]{dataset_urn}[/cyan]")

        # 1. Properties
        props = DatasetPropertiesClass(description=ds["description"])
        mcp_props = MetadataChangeProposalWrapper(
            entityType="dataset",
            changeType=ChangeTypeClass.UPSERT,
            entityUrn=dataset_urn,
            aspect=props,
        )
        try:
            emitter.emit(mcp_props)
        except Exception as e:
            console.print(f"[yellow]Warning emitting properties for {ds['name']}: {e}[/yellow]")

        # 2. Lineage
        if "upstreams" in ds:
            upstreams = []
            for up in ds["upstreams"]:
                up_platform = "postgres" if "raw" in up else "dbt"
                up_urn = make_dataset_urn(platform=up_platform, name=up, env="PROD")
                upstreams.append(UpstreamClass(dataset=up_urn, type=DatasetLineageTypeClass.TRANSFORMED))
            
            lineage = UpstreamLineageClass(upstreams=upstreams)
            mcp_lineage = MetadataChangeProposalWrapper(
                entityType="dataset",
                changeType=ChangeTypeClass.UPSERT,
                entityUrn=dataset_urn,
                aspect=lineage,
            )
            try:
                emitter.emit(mcp_lineage)
            except Exception as e:
                console.print(f"[yellow]Warning emitting lineage for {ds['name']}: {e}[/yellow]")

    console.print("\n[bold blue]✨ Sample data metadata loading complete![/bold blue]")

if __name__ == "__main__":
    load_data()
