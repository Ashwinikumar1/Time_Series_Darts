"""Reference deployment on Google Cloud for Time_Series_Darts.

This repo runs locally (Jupyter notebooks + a Streamlit app, Codes/main.py).
The diagram shows a *reference* way to run the same Darts forecasting pipeline
on Google Cloud. It is NOT an actual deployment.

Render from the repo root:
    python docs/architecture/gcp_architecture.py
"""
from diagrams import Cluster, Diagram, Edge
from diagrams.gcp.analytics import Bigquery
from diagrams.gcp.compute import Run
from diagrams.gcp.devtools import Build, ContainerRegistry, Scheduler
from diagrams.gcp.ml import VertexAI
from diagrams.gcp.operations import Logging, Monitoring
from diagrams.gcp.security import Iam, SecretManager
from diagrams.gcp.storage import GCS
from diagrams.onprem.client import Users

graph_attr = {"fontsize": "20", "bgcolor": "white", "pad": "0.5", "splines": "spline", "nodesep": "0.6", "ranksep": "1.0"}

with Diagram(
    "Time Series Darts — Google Cloud Architecture (Reference Deployment)",
    filename="docs/architecture/gcp_architecture",
    outformat="png",
    show=False,
    direction="LR",
    graph_attr=graph_attr,
):
    analysts = Users("Planners /\nAnalysts")

    with Cluster("Google Cloud Project"):
        with Cluster("Data"):
            raw = GCS("Cloud Storage\nweekly CSVs +\nSO_QTY covariates")
            bq = Bigquery("BigQuery\nseries, benchmark,\nforecasts + MAE")

        with Cluster("Experimentation & Training"):
            workbench = VertexAI("Vertex AI Workbench\nDarts notebooks")
            pipeline = VertexAI("Vertex AI Pipelines\nfilter → split →\ntrain → evaluate")
            experiments = VertexAI("Vertex AI Experiments\n+ Model Registry\n(sweeps, MAE)")
            sched = Scheduler("Cloud Scheduler\nweekly retrain")

        with Cluster("Serving"):
            app = Run("Cloud Run\nStreamlit app\n(Codes/main.py)")

        with Cluster("CI/CD"):
            build = Build("Cloud Build")
            registry = ContainerRegistry("Artifact Registry")

        with Cluster("Security & Operations"):
            secrets = SecretManager("Secret Manager\n(W&B key)")
            iam = Iam("IAM service\naccounts")
            logs = Logging("Cloud Logging")
            mon = Monitoring("Cloud Monitoring")

    raw >> Edge(label="load") >> bq
    bq >> Edge(label="explore") >> workbench
    workbench >> Edge(label="promote code") >> pipeline
    sched >> Edge(label="weekly trigger") >> pipeline
    pipeline >> Edge(label="metrics, models") >> experiments
    pipeline >> Edge(label="forecasts") >> bq

    analysts >> Edge(label="IAP-authenticated") >> app
    app >> Edge(label="read series + forecasts") >> bq

    build >> registry >> Edge(label="deploy image") >> app

    secrets >> Edge(style="dashed", color="gray") >> pipeline
    app >> Edge(style="dotted", color="gray") >> logs
