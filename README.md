# ML Ops Pipeline на базі Kubernetes, Kubeflow, ArgoCD та deployKF

Практичний проєкт № 3 з дисципліни **«DevOps та основи Cloud-застосунків**

## Структура репозиторію

* `kind-config.yaml` — конфігурація локального кластера Kubernetes (`kind`) для базового розгортання Kubeflow Pipelines.

* `ml_pipeline.py` — вихідний код ML-пайплайна класифікації набору даних Iris (компоненти `prepare-data` та `train-model`) на базі `kfp` SDK.

* `iris_pipeline.yaml` — скомпільована специфікація пайплайна для завантаження у Kubeflow Pipelines.

* `requirements.txt` — залежності Python-середовища (`kfp`, `scikit-learn`, `pandas`).

* `app-of-apps.yaml` — кореневий маніфест ArgoCD (патерн *App of Apps*) для розгортання платформи `deployKF` у кластері `k3d`.

* `values.yaml` — конфігураційний файл `deployKF` (налаштування модулів, чартів Istio та користувачів Dex).

* `bitnami-legacy-policy.yaml` — політика мутації Kyverno для автоматичного перенаправлення образів `bitnami/` у `bitnamilegacy/` та оновлення `kube-rbac-proxy`.

* `patch-traefik.json`, `patch-gateway.json` — патчі портів сервісів для маршрутизації трафіку через Traefik та Istio Gateway.

## Інструкція із запуску та демонстрації роботи (CI/CD/CT)

### 1. Запуск кластера та підготовка оточення

1. Запустити **Docker Desktop** та відкрити термінал у директорії проєкту (`D:\DevOps_Project_3`).

2. Запустити кластер `k3d` та перевірити контекст і стан вузла:

   ```
   k3d cluster start kubeflow-gitops
   kubectl config use-context k3d-kubeflow-gitops
   kubectl get nodes
   
   ```

3. Перевірити стан подів ArgoCD та відновити локальні секрети сховища MinIO (за потреби):

   ```
   kubectl get pods -n argocd
   kubectl apply -f minio-secrets-backup.yaml
   
   ```

4. Отримати пароль адміністратора ArgoCD (логін: `admin`) та запустити прокидання порту вебінтерфейсу:

   ```
   kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | ForEach-Object { [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String($_)) }
   kubectl port-forward svc/argocd-server -n argocd 8080:443
   
   ```

5. Вебінтерфейси платформи:

   * **ArgoCD:** `https://localhost:8080`

   * **deployKF Dashboard:** `https://deploykf.example.com:8443` (облікові записи: `admin@example.com` / `admin`, `student@example.com` / `admin`)

### 2. Демонстрація CI/CD (GitOps: GitHub → ArgoCD → Kubernetes)

1. У файлі `values.yaml` (секція `deploykf_core.deploykf_auth.dex.staticPasswords`) додати нового користувача:

   ```
   - email: "defense@example.com"
     password:
       value: "admin"
   
   ```

2. Зафіксувати та відправити зміни у GitHub-репозиторій:

   ```
   git add values.yaml
   git commit -m "Add defense user for CD demo"
   git push origin main
   
   ```

3. У вебінтерфейсі **ArgoCD** (`https://localhost:8080`):

   * Натиснути **Refresh** на картці `deploykf-app-of-apps` — статус застосунку `dkf-core--deploykf-auth` зміниться на `OutOfSync`.

   * Натиснути **Sync** — після синхронізації статус повернеться у `Healthy / Synced`.

4. Перейти у **deployKF** (`https://deploykf.example.com:8443`), вийти з поточного профілю та виконати вхід під новим користувачем `defense@example.com` / `admin`.

### 3. Демонстрація CT (Continuous Training у Kubeflow Pipelines)

1. У панелі **deployKF** обрати робочий простір **`team-1-prod`** та перейти в розділ **Pipelines → Recurring Runs**.

2. Активувати періодичний тригер **`Run of iris_pipeline (ca548)`** (запуск кожні 2 хвилини, `n_estimators = 100`) або створити новий через **+ Create run → Recurring**.

3. Перейти у вкладку **Runs**, відкрити новий автоматично створений запуск і перевірити граф виконання (`prepare-data` → `train-model`) та метрику якості моделі в артефакті **`metrics_out` → Visualization** (`accuracy = 0.9`).

### 4. Додатково: Traefik Dashboard та зупинка кластера

* **Відкрити панель моніторингу Traefik** (у новому вікні термінала):

  ```
  kubectl port-forward -n kube-system deploy/traefik 9000:9000
  
  ```

  Адреса в браузері: `http://localhost:9000/dashboard/#/`

* **Зупинити кластер після завершення роботи:**

  ```
  k3d cluster stop kubeflow-gitops
  
  ```
