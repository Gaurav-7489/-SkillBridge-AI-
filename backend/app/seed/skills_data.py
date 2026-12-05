"""Skill taxonomy seed data.

Tuple layout: (name, category, type, difficulty 1-5, est_hours, aliases, prerequisite slugs, study topics)
Aliases are matched case-insensitively on word boundaries by the skill extractor.
"""

PL, FE, BE, DB, ML, DO, TL, CS, SS = (
    "Programming Languages", "Web Frontend", "Web Backend", "Databases", "Data Science & ML",
    "Cloud & DevOps", "Tools & Practices", "CS Fundamentals", "Soft Skills",
)

SKILLS = [
    # --- programming languages ---
    ("Python", PL, "technical", 2, 40, ["python3"], [], ["Syntax & data types", "Functions & modules", "OOP & dataclasses", "File I/O & exceptions", "Virtual environments & pip"]),
    ("Java", PL, "technical", 3, 50, ["core java", "java se"], [], ["OOP principles", "Collections framework", "Exception handling", "Streams & lambdas", "Concurrency basics"]),
    ("JavaScript", PL, "technical", 2, 40, ["js", "ecmascript", "es6"], [], ["Variables, scope & closures", "Async/await & promises", "DOM manipulation", "Modules", "Array & object methods"]),
    ("TypeScript", PL, "technical", 3, 25, [], ["javascript"], ["Static types & interfaces", "Generics", "Type narrowing", "tsconfig", "Typing React components"]),
    ("C++", PL, "technical", 4, 60, ["cpp", "c plus plus"], [], ["Pointers & memory", "STL containers", "OOP & templates", "RAII & smart pointers"]),
    ("C", PL, "technical", 3, 40, ["c programming"], [], ["Pointers", "Memory management", "Structs & file handling"]),
    ("C#", PL, "technical", 3, 45, ["c sharp", "csharp"], [], ["Language fundamentals", "LINQ", "async/await", "Generics"]),
    ("Go", PL, "technical", 3, 35, ["golang"], [], ["Syntax & types", "Goroutines & channels", "Interfaces", "Modules & testing"]),
    ("Kotlin", PL, "technical", 3, 30, [], ["java"], ["Null safety", "Coroutines", "Collections & lambdas"]),
    ("PHP", PL, "technical", 2, 30, [], [], ["Syntax", "Sessions & forms", "PDO / databases"]),
    ("R", PL, "technical", 3, 30, ["r language", "rstudio"], [], ["Data frames", "ggplot2", "Statistical modelling"]),
    ("Bash", PL, "technical", 2, 15, ["shell scripting", "shell", "bash scripting"], [], ["Pipes & redirection", "Scripting basics", "Text processing (grep/sed/awk)"]),
    # --- frontend ---
    ("HTML", FE, "technical", 1, 12, ["html5"], [], ["Semantic elements", "Forms", "Accessibility basics"]),
    ("CSS", FE, "technical", 2, 20, ["css3", "flexbox", "css grid"], ["html"], ["Box model", "Flexbox & Grid", "Responsive design", "Animations"]),
    ("React", FE, "technical", 3, 45, ["react.js", "reactjs", "react js"], ["javascript", "html", "css"], ["Components & props", "State & hooks", "Routing", "Data fetching", "Testing components"]),
    ("Angular", FE, "technical", 4, 55, ["angularjs", "angular.js"], ["typescript"], ["Components & modules", "Dependency injection", "RxJS", "Routing"]),
    ("Vue.js", FE, "technical", 3, 40, ["vue", "vuejs", "vue js"], ["javascript"], ["Reactivity", "Components", "Vue Router & Pinia"]),
    ("Next.js", FE, "technical", 3, 30, ["nextjs", "next js"], ["react"], ["Routing", "SSR & SSG", "API routes"]),
    ("Tailwind CSS", FE, "technical", 2, 12, ["tailwind", "tailwindcss"], ["css"], ["Utility classes", "Responsive variants", "Theming"]),
    ("Bootstrap", FE, "technical", 1, 10, [], ["css"], ["Grid system", "Components"]),
    ("Redux", FE, "technical", 3, 15, ["redux toolkit"], ["react"], ["Store & reducers", "Redux Toolkit", "Async thunks"]),
    # --- backend ---
    ("Node.js", BE, "technical", 3, 35, ["nodejs", "node js", "node"], ["javascript"], ["Event loop", "npm & modules", "Streams", "Building HTTP servers"]),
    ("Express.js", BE, "technical", 2, 20, ["expressjs", "express.js"], ["node.js"], ["Routing", "Middleware", "Error handling", "Auth"]),
    ("FastAPI", BE, "technical", 3, 25, ["fast api"], ["python"], ["Path operations", "Pydantic models", "Dependency injection", "Async endpoints", "Testing APIs"]),
    ("Django", BE, "technical", 3, 40, ["django rest framework", "drf"], ["python"], ["Models & ORM", "Views & templates", "Admin", "REST framework"]),
    ("Flask", BE, "technical", 2, 25, [], ["python"], ["Routing", "Blueprints", "SQLAlchemy integration"]),
    ("Spring Boot", BE, "technical", 4, 55, ["spring framework", "spring mvc"], ["java"], ["Dependency injection", "REST controllers", "Spring Data JPA", "Security"]),
    ("REST APIs", BE, "technical", 2, 20, ["rest api", "restful", "restful api", "restful apis", "rest"], [], ["HTTP methods & status codes", "Resource design", "Authentication", "Pagination & versioning"]),
    ("GraphQL", BE, "technical", 3, 20, [], ["rest apis"], ["Schemas & resolvers", "Queries & mutations", "N+1 problem"]),
    ("Microservices", BE, "technical", 4, 35, ["micro services", "microservice architecture"], ["rest apis"], ["Service boundaries", "Messaging", "API gateways", "Observability"]),
    ("Authentication & Security", BE, "technical", 3, 25, ["jwt", "oauth", "oauth2", "authentication", "owasp", "web security"], [], ["Password hashing", "JWT & sessions", "OAuth 2.0", "OWASP Top 10"]),
    # --- databases ---
    ("SQL", DB, "technical", 2, 30, ["structured query language", "t-sql", "pl/sql"], [], ["SELECT & filtering", "Joins", "Aggregation & grouping", "Indexes & query plans", "Transactions"]),
    ("PostgreSQL", DB, "technical", 3, 25, ["postgres", "psql"], ["sql"], ["Data types", "Indexes", "JSONB", "Transactions & locking"]),
    ("MySQL", DB, "technical", 2, 20, [], ["sql"], ["Storage engines", "Indexes", "Replication basics"]),
    ("MongoDB", DB, "technical", 2, 20, ["mongo", "mongoose"], [], ["Documents & collections", "Aggregation pipeline", "Indexes"]),
    ("Redis", DB, "technical", 2, 12, [], [], ["Data structures", "Caching patterns", "Pub/Sub"]),
    ("SQLAlchemy", DB, "technical", 3, 18, ["sqlalchemy orm"], ["python", "sql"], ["Engine & sessions", "ORM models", "Relationships", "Alembic migrations"]),
    ("Database Design", DB, "technical", 3, 20, ["data modeling", "data modelling", "normalization", "normalisation", "er diagram", "erd"], ["sql"], ["ER modelling", "Normal forms", "Constraints & keys"]),
    # --- data science & ML ---
    ("Machine Learning", ML, "technical", 4, 80, ["ml", "supervised learning", "unsupervised learning"], ["python", "statistics"], ["Regression & classification", "Model evaluation", "Feature engineering", "Overfitting & regularisation"]),
    ("Deep Learning", ML, "technical", 5, 80, ["neural networks", "neural network", "cnn", "rnn", "lstm"], ["machine learning"], ["Neural network basics", "CNNs", "Sequence models", "Optimisation & training tricks"]),
    ("NLP", ML, "technical", 4, 50, ["natural language processing", "text mining", "text analytics"], ["machine learning"], ["Tokenisation & embeddings", "TF-IDF & bag of words", "Transformers", "Text classification"]),
    ("Computer Vision", ML, "technical", 4, 50, ["image processing", "object detection", "opencv"], ["deep learning"], ["Image basics", "CNN architectures", "Object detection"]),
    ("Pandas", ML, "technical", 2, 20, [], ["python"], ["DataFrames", "Cleaning & merging", "GroupBy", "Time series"]),
    ("NumPy", ML, "technical", 2, 12, [], ["python"], ["Arrays & broadcasting", "Linear algebra", "Vectorisation"]),
    ("Scikit-learn", ML, "technical", 3, 25, ["sklearn", "scikit learn"], ["python", "machine learning"], ["Pipelines", "Model selection", "Metrics"]),
    ("TensorFlow", ML, "technical", 4, 40, ["keras"], ["deep learning"], ["Tensors & autodiff", "Keras API", "Training loops"]),
    ("PyTorch", ML, "technical", 4, 40, ["torch"], ["deep learning"], ["Tensors & autograd", "nn.Module", "Training loops", "Datasets & dataloaders"]),
    ("spaCy", ML, "technical", 3, 15, [], ["nlp"], ["Pipelines", "NER", "Rule-based matching"]),
    ("Statistics", ML, "technical", 3, 35, ["statistical analysis", "hypothesis testing", "probability"], [], ["Descriptive statistics", "Probability distributions", "Hypothesis testing", "Regression"]),
    ("Data Visualization", ML, "technical", 2, 18, ["data visualisation", "matplotlib", "seaborn", "plotly", "tableau", "power bi", "powerbi"], [], ["Chart selection", "Matplotlib/Seaborn", "Dashboards"]),
    ("Data Analysis", ML, "technical", 2, 25, ["data analytics", "exploratory data analysis", "eda"], ["python"], ["EDA workflow", "Cleaning", "Insight communication"]),
    ("MLOps", ML, "technical", 5, 45, ["model deployment", "model serving", "mlflow"], ["machine learning", "docker"], ["Experiment tracking", "Model serving", "Monitoring & drift"]),
    ("Large Language Models", ML, "technical", 4, 30, ["llm", "llms", "generative ai", "prompt engineering", "rag", "langchain"], ["nlp"], ["Prompting", "Retrieval-augmented generation", "Evaluation"]),
    # --- cloud & devops ---
    ("Docker", DO, "technical", 3, 20, ["containers", "containerization", "containerisation", "docker compose"], [], ["Images & containers", "Dockerfile", "Compose", "Networking & volumes"]),
    ("Kubernetes", DO, "technical", 4, 40, ["k8s"], ["docker"], ["Pods & deployments", "Services & ingress", "ConfigMaps & secrets", "Helm basics"]),
    ("AWS", DO, "technical", 3, 45, ["amazon web services", "ec2", "s3", "lambda"], [], ["IAM", "EC2 & S3", "VPC basics", "Serverless"]),
    ("Azure", DO, "technical", 3, 40, ["microsoft azure"], [], ["Core services", "Identity", "App hosting"]),
    ("Google Cloud", DO, "technical", 3, 40, ["gcp", "google cloud platform"], [], ["Core services", "IAM", "Cloud Run"]),
    ("CI/CD", DO, "technical", 3, 18, ["continuous integration", "continuous deployment", "github actions", "jenkins", "gitlab ci"], ["git"], ["Pipelines", "Automated testing", "Deployment strategies"]),
    ("Linux", DO, "technical", 2, 25, ["unix", "ubuntu"], [], ["File system & permissions", "Processes", "Package management", "Networking tools"]),
    ("Terraform", DO, "technical", 4, 25, ["infrastructure as code", "iac"], ["aws"], ["HCL syntax", "State", "Modules"]),
    ("Nginx", DO, "technical", 2, 10, [], ["linux"], ["Reverse proxy", "TLS", "Load balancing"]),
    # --- tools & practices ---
    ("Git", TL, "technical", 1, 12, ["github", "gitlab", "version control", "bitbucket"], [], ["Commits & branches", "Merging & rebasing", "Pull requests", "Resolving conflicts"]),
    ("Testing", TL, "technical", 2, 20, ["unit testing", "unit tests", "pytest", "jest", "junit", "test driven development", "tdd", "selenium", "test automation", "integration testing"], [], ["Unit vs integration tests", "Mocking", "Test coverage", "TDD"]),
    ("Postman", TL, "technical", 1, 6, ["swagger", "openapi"], ["rest apis"], ["Collections", "Environments", "Automated tests"]),
    ("Agile & Scrum", TL, "technical", 1, 8, ["agile", "scrum", "kanban", "jira", "sprint planning"], [], ["Scrum events & roles", "Backlogs", "Estimation"]),
    ("System Design", TL, "technical", 5, 50, ["software architecture", "scalability", "high level design", "low level design"], ["database design"], ["Load balancing & caching", "Data partitioning", "Consistency trade-offs", "Message queues"]),
    ("Web Scraping", TL, "technical", 2, 12, ["beautifulsoup", "scrapy", "web crawler"], ["python"], ["HTTP & HTML parsing", "Respecting robots.txt", "Scraping pipelines"]),
    ("Figma", TL, "technical", 1, 10, ["ui design", "ux design", "wireframing", "prototyping"], [], ["Frames & components", "Auto layout", "Prototyping"]),
    ("Excel", TL, "technical", 1, 12, ["microsoft excel", "ms excel", "spreadsheets", "advanced excel", "pivot tables"], [], ["Formulas", "Pivot tables", "Charts"]),
    # --- CS fundamentals ---
    ("Data Structures", CS, "technical", 3, 50, ["data structures and algorithms", "dsa", "linked list", "binary tree", "hash table"], [], ["Arrays & linked lists", "Stacks & queues", "Trees & graphs", "Hash tables", "Heaps"]),
    ("Algorithms", CS, "technical", 3, 50, ["algorithm design", "dynamic programming", "sorting algorithms", "competitive programming", "leetcode"], ["data structures"], ["Sorting & searching", "Recursion & DP", "Graph algorithms", "Complexity analysis"]),
    ("Object-Oriented Programming", CS, "technical", 2, 20, ["oop", "oops", "object oriented programming", "object oriented"], [], ["Classes & objects", "Inheritance & polymorphism", "SOLID principles", "Design patterns"]),
    ("Operating Systems", CS, "technical", 3, 30, ["os concepts", "operating system"], [], ["Processes & threads", "Scheduling", "Memory management", "Synchronisation"]),
    ("Computer Networks", CS, "technical", 3, 25, ["networking", "tcp/ip"], [], ["OSI & TCP/IP", "HTTP & DNS", "TLS"]),
    ("Design Patterns", CS, "technical", 3, 20, ["software design patterns"], ["object-oriented programming"], ["Creational patterns", "Structural patterns", "Behavioural patterns"]),
    # --- soft skills ---
    ("Communication", SS, "soft", 2, 8, ["communication skills", "verbal communication", "written communication", "presentation skills", "public speaking"], [], ["Clear writing", "Active listening", "Presenting technical ideas"]),
    ("Teamwork", SS, "soft", 2, 6, ["team work", "collaboration", "collaborative", "team player", "cross-functional"], [], ["Working in agile teams", "Code review etiquette", "Conflict resolution"]),
    ("Problem Solving", SS, "soft", 2, 10, ["problem-solving", "analytical skills", "analytical thinking", "critical thinking"], [], ["Breaking down problems", "Debugging mindset", "Root-cause analysis"]),
    ("Leadership", SS, "soft", 3, 10, ["team lead", "led a team", "mentoring", "mentored", "project management"], [], ["Delegation", "Mentoring", "Decision making"]),
    ("Time Management", SS, "soft", 1, 5, ["time-management", "prioritization", "prioritisation", "organizational skills", "organisational skills"], [], ["Planning", "Prioritisation", "Avoiding burnout"]),
    ("Adaptability", SS, "soft", 2, 5, ["quick learner", "fast learner", "willingness to learn", "self-motivated", "self motivated", "flexibility"], [], ["Learning quickly", "Handling change"]),
    ("Creativity", SS, "soft", 2, 5, ["creative thinking"], [], ["Idea generation", "Prototyping"]),
]

# Stage ordering hint for roadmap generation (by category)
CATEGORY_ORDER = [CS, PL, FE, BE, DB, ML, DO, TL, SS]
