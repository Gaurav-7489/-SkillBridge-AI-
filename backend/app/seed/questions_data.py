"""Interview question bank.

Tuple: (role_family|None, category, difficulty, question, [(concept, [keywords...])], reference_answer, skill name|None)
Keywords are matched on lightly-stemmed tokens (phrases allowed). The concepts are the rubric key points.
"""
Q = []
def q(role, cat, diff, text, points, ref, skill=None):
    Q.append((role, cat, diff, text, points, ref, skill))

# ---------------- Technical: general programming ----------------
q(None, "technical", "easy", "What is the difference between a list and a tuple in Python?",
  [("Mutability", ["mutable", "immutable", "cannot be changed", "can be modified"]), ("Syntax", ["square brackets", "parentheses", "[]", "()"]),
   ("Use cases", ["hashable", "dictionary key", "fixed", "heterogeneous", "collection of items"]), ("Performance", ["faster", "memory", "less memory"])],
  "Lists are mutable ordered collections written with square brackets; tuples are immutable and written with parentheses. Because tuples are immutable and hashable they can be dictionary keys, are slightly faster and use less memory, and suit fixed records.", "Python")
q(None, "technical", "medium", "Explain how a Python decorator works and give an example use case.",
  [("Function wrapping", ["wrap", "wraps a function", "higher-order", "takes a function"]), ("Closure", ["closure", "inner function"]), ("@ syntax", ["@", "syntactic sugar"]), ("Use case", ["logging", "authentication", "timing", "caching", "retry"])],
  "A decorator is a callable that takes a function and returns a new function that adds behaviour around it, typically using a closure. The @ syntax is sugar for func = decorator(func). Common uses are logging, timing, caching and authorisation.", "Python")
q(None, "technical", "medium", "What is the difference between a process and a thread?",
  [("Memory", ["memory space", "shared memory", "separate memory", "own memory"]), ("Isolation", ["isolated", "independent", "crash"]), ("Overhead", ["context switch", "lightweight", "overhead"]), ("Concurrency", ["concurrent", "parallel", "synchronis", "race condition", "lock"])],
  "A process has its own address space and resources; threads share the memory of their process. Threads are lighter and cheaper to switch between but need synchronisation (locks) to avoid race conditions, while processes are isolated and safer.", "Operating Systems")
q(None, "technical", "easy", "Explain the four pillars of object-oriented programming.",
  [("Encapsulation", ["encapsulation", "hiding", "private"]), ("Abstraction", ["abstraction", "abstract"]), ("Inheritance", ["inheritance", "inherit", "subclass"]), ("Polymorphism", ["polymorphism", "overriding", "many forms"])],
  "Encapsulation bundles data with methods and hides internals; abstraction exposes only essential behaviour; inheritance lets classes reuse and extend others; polymorphism lets different types be used through the same interface.", "Object-Oriented Programming")
q(None, "technical", "medium", "What is the time complexity of searching in a hash table versus a balanced binary search tree, and why?",
  [("Hash O(1)", ["o(1)", "constant"]), ("Tree O(log n)", ["o(log n)", "logarithmic", "log n"]), ("Collisions", ["collision", "worst case", "o(n)"]), ("Ordering", ["ordered", "sorted", "range", "in-order"])],
  "A hash table gives average O(1) lookups but O(n) in the worst case with many collisions and has no ordering; a balanced BST gives O(log n) guaranteed and keeps keys sorted, supporting range queries.", "Data Structures")
q(None, "technical", "hard", "How would you detect a cycle in a linked list and what is the complexity?",
  [("Two pointers", ["two pointer", "slow and fast", "floyd", "tortoise", "hare"]), ("Time", ["o(n)", "linear"]), ("Space", ["o(1)", "constant space"]), ("Alternative", ["hash set", "visited", "set of nodes"])],
  "Use Floyd's tortoise-and-hare: advance a slow pointer by one and a fast pointer by two; if they meet there is a cycle. It runs in O(n) time and O(1) space. A hash set of visited nodes also works in O(n) time but O(n) space.", "Algorithms")
q(None, "technical", "medium", "What is Git branching and how do you resolve a merge conflict?",
  [("Branch purpose", ["branch", "isolate", "feature"]), ("Merge/rebase", ["merge", "rebase"]), ("Conflict markers", ["conflict marker", "<<<<", "edit the file", "manually"]), ("Commit after resolving", ["commit", "add", "continue"])],
  "A branch is an independent line of development. When two branches change the same lines, Git marks conflicts in the file; you edit to the desired content, stage the file and commit (or continue the rebase).", "Git")
q(None, "technical", "easy", "What is a REST API and what are the common HTTP methods?",
  [("Resource-based", ["resource", "endpoint", "url"]), ("Stateless", ["stateless"]), ("Methods", ["get", "post", "put", "delete", "patch"]), ("Status codes", ["status code", "200", "404", "201"])],
  "REST is a stateless, resource-oriented architectural style over HTTP. GET reads, POST creates, PUT/PATCH update and DELETE removes resources, with status codes such as 200, 201, 400, 404 describing outcomes.", "REST APIs")
q(None, "technical", "medium", "What is the difference between authentication and authorisation, and how does JWT-based authentication work?",
  [("Auth vs authz", ["who you are", "what you can", "permission", "identity"]), ("JWT structure", ["header", "payload", "signature", "token"]), ("Stateless", ["stateless", "no session", "verify"]), ("Expiry/refresh", ["expir", "refresh token", "short-lived"])],
  "Authentication verifies identity; authorisation decides what that identity may do. A JWT is a signed token (header, payload, signature) the client sends with each request; the server verifies the signature without storing a session. Use short expiry plus refresh tokens.", "Authentication & Security")
q(None, "technical", "medium", "What is SQL injection and how do you prevent it?",
  [("Definition", ["untrusted input", "malicious sql", "inject", "user input"]), ("Parameterised queries", ["parameteri", "prepared statement", "placeholders", "bind"]), ("ORM", ["orm", "sqlalchemy"]), ("Least privilege/validation", ["validate", "least privilege", "sanitis", "sanitiz", "escape"])],
  "SQL injection happens when untrusted input is concatenated into a query. Prevent it with parameterised queries/prepared statements or an ORM, input validation and least-privilege database accounts.", "Authentication & Security")

# ---------------- SQL / Databases ----------------
q(None, "technical", "easy", "What is the difference between INNER JOIN and LEFT JOIN?",
  [("Inner join", ["only matching", "matching rows", "both tables", "intersection"]), ("Left join", ["all rows from the left", "left table", "null"]), ("Example", ["example", "customers", "orders"])],
  "INNER JOIN returns only rows with matches in both tables; LEFT JOIN returns every row from the left table and NULLs for right-side columns when no match exists.", "SQL")
q(None, "technical", "medium", "What is database normalisation and what are the first three normal forms?",
  [("Purpose", ["redundancy", "anomal", "consisten"]), ("1NF", ["1nf", "atomic", "first normal"]), ("2NF", ["2nf", "partial dependency", "second normal"]), ("3NF", ["3nf", "transitive", "third normal"])],
  "Normalisation organises tables to reduce redundancy and anomalies. 1NF: atomic values; 2NF: no partial dependency on part of a composite key; 3NF: no transitive dependency on non-key attributes.", "Database Design")
q(None, "technical", "medium", "What is a database index and what are the trade-offs of adding one?",
  [("Speed reads", ["faster", "speed up", "lookup", "b-tree", "b tree"]), ("Write cost", ["slow", "write", "insert", "update overhead"]), ("Storage", ["storage", "disk", "space"]), ("Choose columns", ["where clause", "join", "selective", "frequently queried"])],
  "An index (commonly a B-tree) speeds up lookups, joins and sorting on indexed columns, but costs extra storage and slows writes because it must be maintained. Index selective, frequently filtered columns.", "SQL")
q(None, "technical", "hard", "Explain ACID properties and transaction isolation levels.",
  [("Atomicity", ["atomic", "all or nothing", "rollback"]), ("Consistency", ["consisten"]), ("Isolation", ["isolation", "read committed", "serializable", "repeatable read"]), ("Durability", ["durab", "persist", "committed data"])],
  "ACID: Atomicity (all-or-nothing), Consistency (valid state to valid state), Isolation (concurrent transactions don't interfere; levels like read committed, repeatable read, serializable trade anomalies for performance) and Durability (committed data survives crashes).", "PostgreSQL")

# ---------------- Frontend ----------------
q("Frontend Developer", "technical", "easy", "What is the difference between let, const and var in JavaScript?",
  [("Scope", ["block scope", "function scope", "scoped"]), ("Reassignment", ["reassign", "constant", "cannot be reassigned"]), ("Hoisting", ["hoist", "temporal dead zone"])],
  "var is function-scoped and hoisted; let and const are block-scoped. const cannot be reassigned (objects can still be mutated); let can. let/const are in the temporal dead zone before declaration.", "JavaScript")
q("Frontend Developer", "technical", "medium", "How do React hooks like useState and useEffect work, and when does useEffect run?",
  [("useState", ["state", "usestate", "re-render", "rerender"]), ("useEffect", ["side effect", "useeffect", "after render"]), ("Dependency array", ["dependency array", "dependencies", "empty array", "cleanup"]), ("Rules of hooks", ["top level", "rules of hooks", "inside loops"])],
  "useState stores local state and triggers a re-render when updated. useEffect runs side effects after render; its dependency array controls when it re-runs (empty = once on mount) and it can return a cleanup function. Hooks must be called at the top level.", "React")
q("Frontend Developer", "technical", "medium", "Explain the CSS box model and the difference between Flexbox and Grid.",
  [("Box model", ["content", "padding", "border", "margin"]), ("Flexbox", ["flexbox", "one dimension", "one-dimensional", "row or column"]), ("Grid", ["grid", "two dimension", "two-dimensional", "rows and columns"])],
  "Each element is content plus padding, border and margin. Flexbox lays items out along one axis; Grid handles two-dimensional layouts of rows and columns.", "CSS")
q("Frontend Developer", "technical", "hard", "How would you improve the performance of a slow React application?",
  [("Measure", ["profiler", "measure", "lighthouse", "devtools"]), ("Memoisation", ["memo", "usememo", "usecallback", "re-render"]), ("Code splitting", ["code splitting", "lazy", "bundle"]), ("Lists/images", ["virtualis", "virtualiz", "image", "pagination"])],
  "Measure first with the React Profiler and Lighthouse. Reduce unnecessary re-renders with memo/useMemo/useCallback, split code with lazy loading, virtualise long lists, optimise images and cache API data.", "React")
q("Frontend Developer", "technical", "medium", "How do you make a web page accessible?",
  [("Semantic HTML", ["semantic", "heading", "landmark"]), ("ARIA/labels", ["aria", "label", "alt text", "alt attribute"]), ("Keyboard", ["keyboard", "focus", "tab order"]), ("Contrast", ["contrast", "screen reader", "wcag"])],
  "Use semantic HTML, labels and alt text, ARIA only where needed, ensure keyboard navigation and visible focus, adequate colour contrast and test with a screen reader against WCAG guidelines.", "HTML")

# ---------------- Backend ----------------
q("Backend Developer", "technical", "medium", "How does FastAPI use Pydantic and dependency injection?",
  [("Validation", ["validation", "pydantic", "type hints", "schema"]), ("Dependency injection", ["depends", "dependency injection", "dependencies"]), ("Docs", ["openapi", "swagger", "automatic documentation"]), ("Async", ["async", "await", "asgi"])],
  "FastAPI uses Pydantic models and type hints to validate requests and serialise responses and to generate OpenAPI/Swagger docs automatically. Depends() injects reusable dependencies such as DB sessions or the current user, and it supports async endpoints on ASGI.", "FastAPI")
q("Backend Developer", "technical", "medium", "What is the N+1 query problem and how do you fix it?",
  [("Definition", ["one query", "n queries", "extra queries", "lazy load"]), ("Eager loading", ["eager", "joinedload", "selectinload", "prefetch", "join"]), ("Batching", ["batch", "in clause", "single query"]), ("Detection", ["log", "profil", "count queries"])],
  "N+1 occurs when loading a list triggers one query for the list and N more for related rows. Fix it with eager loading/joins or batched IN queries, and detect it by logging query counts.", "SQLAlchemy")
q("Backend Developer", "technical", "hard", "How would you design rate limiting for a public API?",
  [("Algorithm", ["token bucket", "sliding window", "fixed window", "leaky bucket"]), ("Shared store", ["redis", "distributed", "shared store"]), ("Response", ["429", "retry-after", "too many requests"]), ("Keys", ["per user", "ip address", "api key"])],
  "Pick an algorithm such as token bucket or sliding window, keep counters in a shared store like Redis so all instances agree, key limits by user/API key/IP, and return HTTP 429 with Retry-After.", "REST APIs")
q("Backend Developer", "technical", "medium", "What is the difference between synchronous and asynchronous request handling, and when is async useful?",
  [("Blocking", ["block", "wait", "thread"]), ("Event loop", ["event loop", "non-blocking", "coroutine"]), ("I/O bound", ["i/o", "io-bound", "network", "database call"]), ("CPU bound", ["cpu-bound", "cpu bound", "worker", "process pool"])],
  "Synchronous handlers block a worker while waiting; async handlers yield to an event loop during I/O waits so one worker handles many requests. Async helps I/O-bound workloads; CPU-bound work needs worker processes.", "Node.js")
q("Backend Developer", "technical", "medium", "What are database migrations and why use them?",
  [("Schema versioning", ["version", "schema change", "history"]), ("Repeatable", ["repeatable", "reproducible", "environments", "team"]), ("Rollback", ["rollback", "downgrade", "revert"]), ("Tools", ["alembic", "flyway", "django migrations", "liquibase"])],
  "Migrations are versioned, scripted schema changes applied consistently across environments, with upgrade/downgrade support, using tools like Alembic, Flyway or Django migrations.", "Database Design")

# ---------------- Full stack ----------------
q("Full Stack Developer", "technical", "medium", "Walk me through what happens when a user submits a login form in a React + API application.",
  [("Client request", ["axios", "fetch", "post request", "form submit"]), ("Server validation", ["validate", "verify password", "hash"]), ("Token", ["jwt", "token", "session", "cookie"]), ("Client state", ["store", "context", "redirect", "protected route"])],
  "The client posts credentials over HTTPS, the server validates input and verifies the password hash, returns a token or sets a cookie, and the client stores auth state and redirects to protected routes, sending the token on later requests.", "REST APIs")
q("Full Stack Developer", "technical", "medium", "What is CORS and why does it exist?",
  [("Same-origin", ["same-origin", "same origin", "browser"]), ("Headers", ["access-control", "origin header", "allowed origins"]), ("Preflight", ["preflight", "options"]), ("Security", ["security", "unauthorised", "unauthorized", "malicious site"])],
  "Browsers block cross-origin requests by default (same-origin policy). CORS lets a server declare allowed origins via Access-Control-* headers, with preflight OPTIONS requests for non-simple requests.", "REST APIs")

# ---------------- Data / ML ----------------
q("Data Scientist", "technical", "easy", "What is overfitting and how can you reduce it?",
  [("Definition", ["memoris", "noise", "training data", "generalis", "generaliz"]), ("Validation", ["cross-validation", "validation set", "hold-out", "test set"]), ("Regularisation", ["regulari", "l1", "l2", "dropout"]), ("More data/simplify", ["more data", "simpler model", "early stopping", "feature selection"])],
  "Overfitting means the model memorises noise in the training data and generalises poorly. Reduce it with cross-validation, regularisation, simpler models, more data, early stopping and feature selection.", "Machine Learning")
q("Data Scientist", "technical", "medium", "Explain precision, recall and F1-score and when you would favour one over the other.",
  [("Precision", ["precision", "false positive"]), ("Recall", ["recall", "false negative", "sensitivity"]), ("F1", ["f1", "harmonic mean"]), ("Trade-off example", ["fraud", "cancer", "spam", "imbalanced", "trade-off"])],
  "Precision = TP/(TP+FP); recall = TP/(TP+FN); F1 is their harmonic mean. Favour recall when missing positives is costly (disease screening) and precision when false alarms are costly (spam). Accuracy misleads on imbalanced data.", "Machine Learning")
q("Data Scientist", "technical", "medium", "What is the bias-variance trade-off?",
  [("Bias", ["bias", "underfit", "too simple"]), ("Variance", ["variance", "overfit", "sensitive"]), ("Trade-off", ["trade-off", "balance", "complexity"]), ("Remedies", ["regulari", "ensemble", "cross-validation", "more data"])],
  "High bias models underfit (too simple), high variance models overfit (too sensitive to training data). Increasing complexity lowers bias but raises variance; aim for a balance using validation, regularisation and ensembles.", "Machine Learning")
q("Data Scientist", "technical", "medium", "How does TF-IDF work and when would you use it?",
  [("Term frequency", ["term frequency", "tf", "count of a word"]), ("Inverse document frequency", ["inverse document frequency", "idf", "rare words", "across documents"]), ("Weighting", ["weight", "importance", "downweight", "common words"]), ("Use case", ["search", "text classification", "similarity", "cosine"])],
  "TF-IDF weights a term by how often it appears in a document (TF) times how rare it is across the corpus (IDF), so common words are down-weighted. It's used for search, text classification and cosine-similarity based document matching.", "NLP")
q("Data Scientist", "technical", "easy", "How do you handle missing values in a dataset?",
  [("Investigate", ["understand", "why missing", "pattern", "investigate"]), ("Drop", ["drop", "remove", "delete rows"]), ("Impute", ["impute", "mean", "median", "mode", "fill"]), ("Model-based/flag", ["indicator", "knn", "model-based", "flag"])],
  "First understand why data is missing. Then drop rows/columns if few, or impute with mean/median/mode, model-based imputation, and consider adding a missing-indicator feature.", "Pandas")
q("Machine Learning Engineer", "technical", "medium", "What is data leakage in machine learning and how do you prevent it?",
  [("Definition", ["information from test", "future information", "leak", "unseen data"]), ("Split first", ["split before", "train test split", "before preprocessing"]), ("Pipelines", ["pipeline", "fit on train", "transform"]), ("Time series", ["time-based", "temporal", "future"])],
  "Leakage is when information from outside the training set (e.g. test data or future values) influences training and inflates metrics. Split first, fit preprocessing only on training data using pipelines, and use time-based splits for temporal data.", "Scikit-learn")
q("Machine Learning Engineer", "technical", "hard", "How would you deploy a trained model to production and monitor it?",
  [("Serving", ["api", "fastapi", "docker", "container", "batch"]), ("Versioning", ["version", "registry", "mlflow", "reproducib"]), ("Monitoring", ["monitor", "latency", "drift", "logging"]), ("Retraining", ["retrain", "feedback", "ab test", "a/b", "rollback"])],
  "Package the model and preprocessing in a container behind an API (or batch job), version models and data in a registry, monitor latency, errors and data/prediction drift, and have a retraining and rollback strategy with A/B or shadow testing.", "MLOps")
q("Machine Learning Engineer", "technical", "medium", "What is gradient descent and what does the learning rate do?",
  [("Minimise loss", ["minimi", "loss function", "cost function"]), ("Gradient direction", ["gradient", "derivative", "steepest"]), ("Learning rate", ["learning rate", "step size"]), ("Problems", ["diverge", "overshoot", "slow", "local minim"])],
  "Gradient descent iteratively updates parameters in the direction opposite the loss gradient. The learning rate controls step size: too large overshoots or diverges, too small converges slowly.", "Deep Learning")
q("Data Analyst", "technical", "easy", "What is the difference between WHERE and HAVING in SQL?",
  [("WHERE rows", ["before grouping", "filters rows", "individual rows"]), ("HAVING groups", ["after grouping", "aggregate", "group by"]), ("Example", ["count", "sum", "example"])],
  "WHERE filters individual rows before grouping; HAVING filters groups after aggregation (e.g. HAVING COUNT(*) > 5).", "SQL")
q("Data Analyst", "technical", "medium", "How would you choose the right chart for a dataset and audience?",
  [("Question first", ["question", "message", "audience"]), ("Comparison/trend", ["bar", "line", "trend", "comparison"]), ("Distribution/relationship", ["histogram", "scatter", "distribution", "correlation"]), ("Clarity", ["clutter", "labels", "colour", "color", "simple"])],
  "Start from the question and audience. Bars compare categories, lines show trends, histograms show distribution and scatter plots show relationships. Keep charts uncluttered with clear labels and accessible colours.", "Data Visualization")
q("Data Analyst", "technical", "medium", "A key metric dropped 20% last week. How do you investigate?",
  [("Verify data", ["data quality", "pipeline", "tracking", "verify the data"]), ("Segment", ["segment", "break down", "by region", "by product", "cohort"]), ("Hypotheses", ["hypothes", "seasonal", "release", "campaign", "external"]), ("Communicate", ["stakeholder", "report", "recommend"])],
  "First verify the data/tracking is correct, then segment the metric by dimensions to localise the drop, form hypotheses (releases, seasonality, campaigns), test them with data and report findings and recommendations to stakeholders.", "Data Analysis")
q("DevOps Engineer", "technical", "easy", "What is the difference between a Docker image and a container?",
  [("Image", ["template", "blueprint", "read-only", "layers"]), ("Container", ["running instance", "instance", "process", "runtime"]), ("Dockerfile", ["dockerfile", "build"])],
  "An image is a read-only layered template built from a Dockerfile; a container is a running instance of an image with a writable layer.", "Docker")
q("DevOps Engineer", "technical", "medium", "Explain a typical CI/CD pipeline and its stages.",
  [("CI stage", ["build", "lint", "unit test", "commit"]), ("Artifact", ["artifact", "image", "registry"]), ("CD", ["deploy", "staging", "production", "release"]), ("Feedback/rollback", ["rollback", "notification", "approval", "blue-green", "canary"])],
  "On each commit CI builds, lints and tests the code, produces an artifact/image and stores it in a registry; CD deploys to staging then production, often with approvals, canary/blue-green strategies and rollback.", "CI/CD")
q("DevOps Engineer", "technical", "hard", "How does Kubernetes keep an application running when a pod crashes?",
  [("Deployment/ReplicaSet", ["deployment", "replicaset", "desired state"]), ("Self-healing", ["restart", "self-heal", "reschedule"]), ("Probes", ["liveness", "readiness", "probe"]), ("Service", ["service", "load balanc", "endpoint"])],
  "A Deployment/ReplicaSet keeps the desired number of pods, recreating failed ones; liveness/readiness probes detect unhealthy pods and Services route traffic only to ready pods.", "Kubernetes")
q("QA Engineer", "technical", "easy", "What is the difference between functional and non-functional testing?",
  [("Functional", ["requirements", "features", "behaviour", "behavior"]), ("Non-functional", ["performance", "security", "usability", "load"]), ("Examples", ["example", "unit", "regression", "smoke"])],
  "Functional testing checks that features behave according to requirements; non-functional testing checks qualities like performance, security, usability and reliability.", "Testing")
q("QA Engineer", "technical", "medium", "How do you decide what to automate in testing?",
  [("Repetitive", ["repetitive", "regression", "repeated"]), ("Stable", ["stable", "critical", "high risk"]), ("ROI", ["roi", "cost", "maintenance", "effort"]), ("Manual", ["exploratory", "manual", "usability"])],
  "Automate repetitive, stable, high-risk regression and data-heavy tests where the return outweighs maintenance; keep exploratory and usability testing manual.", "Testing")
q("Cloud Engineer", "technical", "medium", "What is IAM and what is the principle of least privilege?",
  [("IAM", ["identity", "access management", "users", "roles", "policies"]), ("Least privilege", ["least privilege", "minimum permissions", "only the access"]), ("Roles over keys", ["role", "temporary credentials", "mfa"]), ("Audit", ["audit", "cloudtrail", "review", "logging"])],
  "IAM controls who can access which cloud resources via users, roles and policies. Least privilege grants only the permissions needed, prefers roles with temporary credentials and MFA, and is audited regularly.", "AWS")
q("Software Developer", "technical", "medium", "Explain the SOLID principles with a brief example of one.",
  [("Single responsibility", ["single responsibility", "one reason to change"]), ("Open/closed", ["open/closed", "open closed", "extension"]), ("Liskov / ISP / DIP", ["liskov", "interface segregation", "dependency inversion"]), ("Example", ["example", "class", "interface"])],
  "SOLID: Single responsibility, Open/closed, Liskov substitution, Interface segregation and Dependency inversion. For example, a class should have one reason to change, so separate report formatting from data access.", "Object-Oriented Programming")
q("Software Developer", "technical", "hard", "Explain how you would design a URL shortener.",
  [("API", ["api", "endpoint", "redirect"]), ("ID generation", ["hash", "base62", "counter", "unique id"]), ("Storage/cache", ["database", "cache", "redis", "key-value"]), ("Scale", ["scale", "shard", "replica", "load balanc", "analytics"])],
  "Expose create and redirect endpoints, generate unique short codes (base62 of a counter or hash), store mappings in a key-value/relational store with a cache for hot links, and scale with replicas, sharding and load balancers; consider expiry and abuse.", "System Design")

# ---------------- HR ----------------
q(None, "hr", "easy", "Tell me about yourself.",
  [("Background", ["student", "studying", "degree", "background", "bca", "graduate"]), ("Skills/projects", ["skills", "project", "learned", "built"]), ("Goal", ["goal", "looking for", "career", "interested in", "aspire"])],
  "A concise professional summary: your education and background, key skills and projects, and what role you are seeking and why.")
q(None, "hr", "easy", "Why do you want to work for our company?",
  [("Research", ["research", "product", "mission", "values", "know about"]), ("Fit", ["skills", "align", "fit", "contribute"]), ("Growth", ["learn", "grow", "opportunit"])],
  "Show you researched the company's products and values, connect them to your skills, and explain what you hope to learn and contribute.")
q(None, "hr", "medium", "What are your strengths and weaknesses?",
  [("Strength with evidence", ["strength", "example", "for instance", "project"]), ("Real weakness", ["weakness", "struggle", "used to", "challenge"]), ("Improvement", ["improv", "working on", "learning", "steps"])],
  "Pick a genuine strength backed by an example, and a real weakness with concrete steps you are taking to improve it.")
q(None, "hr", "medium", "Where do you see yourself in five years?",
  [("Skill growth", ["grow", "expert", "skills", "learn"]), ("Contribution", ["contribute", "team", "impact", "responsib"]), ("Realistic", ["senior", "lead", "mentor", "role"])],
  "Describe realistic growth: deepening skills, taking on more responsibility and contributing to the team, aligned with the role.")
q(None, "hr", "easy", "How do you stay updated with new technologies?",
  [("Sources", ["blog", "documentation", "course", "youtube", "newsletter", "podcast"]), ("Practice", ["project", "practice", "build", "hands-on"]), ("Community", ["community", "github", "hackathon", "meetup"])],
  "Mention concrete sources (docs, courses, blogs), applying them in hands-on projects and engaging with communities.")
q(None, "hr", "medium", "Why should we hire you over other candidates?",
  [("Relevant skills", ["skills", "experience", "project"]), ("Evidence", ["example", "built", "achieved", "result"]), ("Attitude", ["learn", "team", "motivated", "reliable"])],
  "Connect your most relevant skills and evidence of results to the role's needs, plus your attitude to learning and teamwork - without disparaging others.")
q(None, "hr", "hard", "Are you comfortable relocating or working in a different shift or time zone, and why?",
  [("Direct answer", ["yes", "comfortable", "open to", "flexible", "prefer"]), ("Reasoning", ["because", "reason", "family", "commitment"]), ("Practicalities", ["notice", "arrange", "plan", "communicat"])],
  "Answer honestly and directly, explain your reasoning and practical considerations.")

# ---------------- Behavioural ----------------
q(None, "behavioural", "easy", "Tell me about a project you are proud of.",
  [("Context", ["project", "built", "developed"]), ("Your role", ["my role", "i was responsible", "i designed", "i implemented"]), ("Result", ["result", "outcome", "learned", "users", "improved"])],
  "Use STAR: describe the project (situation), your responsibility (task), what you personally did (action) and the result or lesson.")
q(None, "behavioural", "medium", "Describe a time you faced a difficult technical problem. How did you solve it?",
  [("Problem", ["problem", "bug", "issue", "challenge"]), ("Approach", ["debug", "research", "tried", "broke down", "tested", "investigat"]), ("Resolution", ["solved", "fixed", "resolved", "result"]), ("Learning", ["learned", "next time", "lesson"])],
  "Use STAR: describe the problem, how you investigated step by step, the solution and what you learned.")
q(None, "behavioural", "medium", "Tell me about a time you worked in a team and there was a disagreement.",
  [("Disagreement", ["disagree", "conflict", "different opinion"]), ("Listening/communication", ["listen", "discuss", "talked", "understand", "communicat"]), ("Resolution", ["agreed", "compromise", "decided", "resolved", "outcome"]), ("Learning", ["learned", "respect", "improved"])],
  "Show you listened, communicated respectfully, found common ground and learned from it.")
q(None, "behavioural", "medium", "Describe a time you failed or made a mistake. What did you learn?",
  [("Honest account", ["mistake", "failed", "wrong", "missed"]), ("Ownership", ["my responsibility", "i took", "i own", "i admitted", "accountab"]), ("Fix", ["fixed", "corrected", "recovered", "resolved"]), ("Lesson", ["learned", "now i", "process", "prevent"])],
  "Own the mistake without blame, explain how you corrected it, and the process change you made afterwards.")
q(None, "behavioural", "hard", "Tell me about a time you had to learn a new technology quickly to meet a deadline.",
  [("Deadline context", ["deadline", "time", "tight"]), ("Learning plan", ["documentation", "tutorial", "course", "practice", "plan", "asked"]), ("Delivery", ["delivered", "completed", "shipped", "submitted"]), ("Reflection", ["learned", "confidence", "apply"])],
  "Describe the constraint, your learning plan and resources, how you delivered, and what you'd repeat.")
q(None, "behavioural", "medium", "Describe a situation where you showed leadership, even without a formal title.",
  [("Initiative", ["initiative", "volunteered", "took the lead", "organis", "organiz"]), ("Coordination", ["team", "delegat", "coordinat", "guided", "mentor"]), ("Outcome", ["result", "success", "completed", "improved"])],
  "Show initiative, how you coordinated others, and the outcome.")

# ---------------- Situational ----------------
q(None, "situational", "medium", "You discover a critical bug in production an hour before a release. What do you do?",
  [("Assess severity", ["assess", "severity", "impact", "reproduce"]), ("Communicate", ["inform", "communicat", "team lead", "stakeholder", "notify"]), ("Fix or rollback", ["rollback", "roll back", "hotfix", "delay the release", "fix"]), ("Post-mortem", ["root cause", "post-mortem", "postmortem", "prevent", "test"])],
  "Assess impact, tell the team and stakeholders immediately, choose between a hotfix, rollback or delaying the release, then do root-cause analysis and add tests.")
q(None, "situational", "medium", "Your teammate's code review feedback seems wrong to you. How do you respond?",
  [("Understand", ["understand", "ask", "listen", "clarif"]), ("Evidence", ["evidence", "benchmark", "documentation", "example", "test"]), ("Respect", ["respect", "polite", "constructive", "open-minded"]), ("Escalate/agree", ["tech lead", "agree", "compromise", "team standards", "decide"])],
  "Ask clarifying questions, present evidence respectfully, stay open to being wrong and escalate to a lead or follow team standards if you still disagree.")
q(None, "situational", "hard", "You are given a task with unclear requirements and the product owner is unavailable. What do you do?",
  [("Clarify", ["clarif", "questions", "assumption", "document"]), ("Alternative contacts", ["teammate", "stakeholder", "previous tickets", "slack", "email"]), ("Deliver incrementally", ["prototype", "small", "iterate", "incremental", "draft"]), ("Validate", ["validate", "feedback", "confirm", "review"])],
  "List assumptions, seek answers from other stakeholders or past tickets, build a small incremental version and validate it early.")
q(None, "situational", "medium", "You have three urgent tasks and time to finish only one today. How do you prioritise?",
  [("Impact/urgency", ["impact", "urgent", "priority", "deadline", "business value"]), ("Communicate", ["communicat", "inform", "manager", "stakeholder", "expectation"]), ("Plan", ["plan", "schedule", "delegate", "break down"]), ("Trade-off", ["trade-off", "defer", "negotiate"])],
  "Rank by impact and deadlines, communicate trade-offs to stakeholders, negotiate or delegate where possible and plan the remainder.")
q("Data Scientist", "situational", "hard", "Your model has 95% accuracy in testing but performs poorly in production. What could be wrong?",
  [("Data drift", ["drift", "distribution", "different data"]), ("Leakage", ["leakage", "leak"]), ("Imbalance/metric", ["imbalanc", "metric", "precision", "recall", "accuracy is misleading"]), ("Investigate", ["monitor", "log", "compare", "investigat"])],
  "Likely causes include data leakage, a train/production distribution shift, class imbalance with a misleading accuracy metric, or preprocessing differences. Compare feature distributions, check leakage and track precision/recall in production.")
q("Backend Developer", "situational", "medium", "An API endpoint has become slow as data grew. How do you diagnose and fix it?",
  [("Measure", ["profil", "measure", "logs", "monitor", "explain analyze"]), ("Database", ["index", "query", "n+1", "pagination"]), ("Caching", ["cache", "redis"]), ("Verify", ["load test", "benchmark", "verify", "compare"])],
  "Measure first (profiling, query plans), then fix the biggest cost: add indexes, remove N+1 queries, paginate, add caching, and verify with load tests.")
