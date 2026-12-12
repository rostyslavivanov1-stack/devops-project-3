from kfp import dsl, compiler
from kfp.dsl import Input, Output, Dataset, Metrics

@dsl.component(base_image="python:3.11-slim", packages_to_install=["scikit-learn", "pandas"])
def prepare_data(dataset_out: Output[Dataset]) -> None:
    from typing import cast
    import pandas as pd
    from sklearn.datasets import load_iris
    from sklearn.utils import Bunch

    iris: Bunch = cast(Bunch, load_iris(as_frame=True))
    df: pd.DataFrame = iris.frame
    df.to_csv(dataset_out.path, index=False)

@dsl.component(base_image="python:3.11-slim", packages_to_install=["scikit-learn", "pandas"])
def train_model(dataset_in: Input[Dataset], metrics_out: Output[Metrics], n_estimators: int = 50) -> None:
    import numpy as np
    import pandas as pd
    from sklearn.model_selection import train_test_split
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import accuracy_score

    df: pd.DataFrame = pd.read_csv(dataset_in.path)
    X: pd.DataFrame = df.drop(columns=["target"])
    y: pd.Series = df["target"]

    X_train: pd.DataFrame
    X_test: pd.DataFrame
    y_train: pd.Series
    y_test: pd.Series
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=8)

    classifier: RandomForestClassifier = RandomForestClassifier(n_estimators=n_estimators, random_state=8)
    classifier.fit(X_train, y_train)

    predictions: np.ndarray = classifier.predict(X_test)
    accuracy: float = float(accuracy_score(y_test, predictions))
    metrics_out.log_metric("accuracy", accuracy)

@dsl.pipeline(name="iris-classification-pipeline", description="Simple two-step ML pipeline for Kubeflow")
def iris_pipeline(n_estimators: int = 50):
    prepare_data_task = ( 
        prepare_data() # type: ignore[call-arg]
        .set_cpu_limit("500m")
        .set_memory_request("512Mi")
        .set_memory_limit("1Gi")
    )

    train_model_task = (
        train_model(dataset_in=prepare_data_task.outputs["dataset_out"], n_estimators=n_estimators)  # type: ignore[call-arg]
        .set_cpu_request("1")       
        .set_cpu_limit("2")         
        .set_memory_request("1Gi")   
        .set_memory_limit("2Gi")    
    )
    
if __name__ == "__main__":
    compiler.Compiler().compile(pipeline_func=iris_pipeline, package_path="iris_pipeline.yaml") # type: ignore[arg-type]
    print("Compiled successfully: iris_pipeline.yaml")