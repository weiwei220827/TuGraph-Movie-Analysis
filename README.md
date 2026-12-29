# 基于 TuGraph 的电影制片关系图数据库构建与查询实验

## 一、实验目的

以电影与制片人的关联数据为例，在 TuGraph 图数据库中建立人物、电影及其制片关系模型。通过数据导入、节点与关系的增删改查以及聚合查询，熟悉属性图的建立方法和 Cypher 查询语言，并验证数据操作的正确性。

## 二、TuGraph 平台安装与部署

本实验采用 Docker 部署 TuGraph 4.5.2。首先安装并启动 Docker，从 TuGraph 官方发布源下载运行镜像，并将镜像导入 Docker。

随后配置数据存储目录和服务端口，启动 TuGraph 容器，检查容器运行状态，确认数据库服务正常启动。

服务启动后，使用浏览器访问 Web 控制台，以管理员账号登录系统，进入图管理界面。登录成功后的界面如图 1 所示。

![实验图 1](images/figure_01.png)

图 1 TuGraph Web 控制台登录成功

## 三、数据预处理与图模型建立

### （一）数据来源与预处理

实验使用课程提供的 movie.csv、person.csv 和 produce.csv。前两个文件存储电影与人物属性，第三个文件记录人物与电影之间的制片关系。读取文件时跳过电影表、人物表中的两行声明信息，关系表按无表头格式读取；统一文本编码并检查整型字段、重复主键、重复关系和关系端点。

人物表中四条姓名存在字符编码损坏，根据原始姓名、编号和公开资料进行修正，保留修正记录。处理后数据的重复主键、重复边及缺失关系端点数量均为 0，统计结果见表 1。

表 1 清洗后数据统计

| 数据文件 | 记录数 | 重复记录 | 缺失端点 |
| --- | --- | --- | --- |
| person.csv | 665 | 0 | — |
| movie.csv | 54 | 0 | — |
| produce.csv | 60 | 0 | 0 |

### （二）图模型设计

创建 movie_graph 图，其中 person 和 movie 为两类顶点标签，各自以 id 为主键；produce 为从 person 指向 movie 的有向边，表示某个人参与某部电影的制片工作。图模式如图 2 所示。

表 2 图数据库标签及主要属性

| 标签 | 类型 | 主要字段或约束 |
| --- | --- | --- |
| person | 顶点 | id、name、born、poster_image |
| movie | 顶点 | id、title、tagline、summary、duration、rated、poster_image |
| produce | 边 | person → movie；无边属性 |

![实验图 2](images/figure_02.png)

图 2 TuGraph 中的人物与电影关系模型

## 四、模型建立与数据导入

### （一）图及标签创建

先建立 movie_graph，再在该图中创建两个顶点标签和制片关系标签。以人物标签为例，id 类型为 INT32 且作为主键，name 为字符串类型。produce 边约束起点必须为 person，终点必须为 movie。核心 Cypher 语句如下（长语句按行整理）：

```cypher
CALL dbms.graph.createGraph('movie_graph',
    'Film producer course experiment', 1)
CALL db.createVertexLabel("person","id","id","int32",false,
    "name","string",false,"born","int32",true,"poster_image","string",true)
CALL db.createVertexLabel("movie","id","id","int32",false,
    "title","string",false,"tagline","string",false,"summary","string",true,
    "poster_image","string",true,"duration","int32",false,"rated","string",true)
CALL db.createEdgeLabel("produce","[[\"person\",\"movie\"]]")
```

### （二）导入数据与完整性验证

按照预处理得到的 CSV 文件及字段映射，先导入人物和电影节点，再按两端 id 建立制片关系。初次批量写入的返回数量与库中实际节点数不一致，随后按主键及完整属性比对，补入缺失的 651 个人物、52 部电影和全部 60 条制片关系。导入日志确认逐条核验通过，见图 3。

![实验图 3](images/figure_03.png)

图 3 数据导入与核验结果（终端记录）

```cypher
MATCH (n:person) RETURN count(n) AS person_count
MATCH (n:movie) RETURN count(n) AS movie_count
MATCH (:person)-[r:produce]->(:movie) RETURN count(r) AS produce_count
```

表 3 数据库导入结果

| 项目 | 预处理数据 | 数据库统计 |
| --- | --- | --- |
| 人物节点 | 665 | 665 |
| 电影节点 | 54 | 54 |
| 制片关系 | 60 | 60 |
| 节点总数 | 719 | 719 |

导入后的节点数、关系数与处理后数据一致，进一步以编号和属性逐条核对，数据库导出的集合与输入集合一致。

## 五、图数据库增删改查实验

### （一）新增操作（CREATE）

为避免修改原始电影数据，创建 id 为 900001 的测试制片人和 id 为 900002 的测试电影，电影初始时长为 120 分钟，并在两者之间创建一条 produce 关系。操作前已确认测试编号不存在。

```cypher
CREATE (p:person {id:900001,name:'Test Producer'})
RETURN p.id AS person_id,p.name AS producer
CREATE (m:movie {id:900002,title:'Graph Database Experiment',
    tagline:'Temporary test',duration:120})
RETURN m.id AS movie_id,m.duration AS duration
MATCH (p:person {id:900001}), (m:movie {id:900002})
CREATE (p)-[r:produce]->(m)
RETURN p.id AS person_id,m.id AS movie_id,count(r) AS edges
```

![实验图 4](images/figure_04.png)

图 4 新增人物、电影及制片关系的运行结果（终端记录）

### （二）查询操作（MATCH）

使用 MATCH 匹配测试人物与电影之间的制片关系，同时返回人物编号、姓名、电影编号、名称和时长，以验证新增数据及关系是否建立成功。

```cypher
MATCH (p:person {id:900001})-[r:produce]->(m:movie {id:900002})
RETURN p.id AS person_id,p.name AS producer,m.id AS movie_id,
    m.title AS title,m.duration AS duration
```

![实验图 5](images/figure_05.png)

图 5 查询测试关系及原始电影关系的运行结果（终端记录）

### （三）修改操作（SET）

对已创建的测试关系进行属性更新，将人物名称由 Test Producer 改为 Updated Producer，并将电影时长从 120 分钟调整为 150 分钟。

```cypher
MATCH (p:person {id:900001})-[:produce]->(m:movie {id:900002})
SET p.name='Updated Producer',m.duration=150
RETURN p.name AS producer,m.duration AS duration
```

![实验图 6](images/figure_06.png)

图 6 修改前的属性查询结果（终端记录）

![实验图 7](images/figure_07.png)

图 7 修改后的属性查询结果（终端记录）

### （四）删除操作（DELETE）

先删除测试制片关系，再分别删除临时人物和电影节点。删除完成后重新查询三个对象，匹配数量均为 0，说明临时测试数据已经清理。

```cypher
MATCH (:person {id:900001})-[r:produce]->(:movie {id:900002}) DELETE r
MATCH (p:person {id:900001}) DELETE p
MATCH (m:movie {id:900002}) DELETE m
```

![实验图 8](images/figure_08.png)

图 8 删除操作及验证结果（终端记录）

## 六、聚合查询与结果分析

### （一）制片人参与电影数量统计

在电影制片关系网络中，制片人参与电影的数量可反映其在本数据集中的制片活动范围。设计聚合查询，沿 person 到 movie 的 produce 边匹配每位制片人，使用 count(DISTINCT m.id) 统计不同电影的数量，按照数量降序、人物编号升序排序，取前十名。

```cypher
MATCH (p:person)-[:produce]->(m:movie)
RETURN p.id AS person_id,p.name AS producer,
    count(DISTINCT m.id) AS movie_count
ORDER BY movie_count DESC,person_id ASC LIMIT 10
```

![实验图 9](images/figure_09.png)

图 9 制片人电影数量聚合查询结果（终端记录）

表 4 制片人参与电影数量前十名

| 人物编号 | 制片人 | 电影数量 |
| --- | --- | --- |
| 665 | Bob Weinstein | 4 |
| 666 | Harvey Weinstein | 4 |
| 15 | Joel Silver | 3 |
| 549 | Christopher Nolan | 3 |
| 664 | Peter Jackson | 3 |
| 491 | Francis Ford Coppola | 2 |
| 725 | Gary Kurtz | 2 |
| 728 | George Lucas | 2 |
| 13 | Lily Wachowski | 1 |
| 14 | Lana Wachowski | 1 |

结果显示，Bob Weinstein 和 Harvey Weinstein 均关联 4 部电影，位于本数据集首位；Joel Silver、Christopher Nolan 和 Peter Jackson 各关联 3 部电影。这里的统计仅反映课程数据中的制片关系，不代表这些制片人的全部职业作品数量。

### （二）电影制片人数统计

进一步从电影角度统计关联的不同制片人数。使用 count(DISTINCT p.id) 对人物编号去重计数，按照制片人数降序、电影编号升序排列，获得前十部电影。

```cypher
MATCH (p:person)-[:produce]->(m:movie)
RETURN m.id AS movie_id,m.title AS movie_title,
    count(DISTINCT p.id) AS producer_count
ORDER BY producer_count DESC,movie_id ASC LIMIT 10
```

![实验图 10](images/figure_10.png)

图 10 电影制片人数聚合查询结果（终端记录）

表 5 电影制片人数前十名

| 电影编号 | 电影名称 | 制片人数 |
| --- | --- | --- |
| 130 | Cloud Atlas | 3 |
| 641 | The Lord of the Rings: The Return of the King | 3 |
| 698 | The Lord of the Rings: The Fellowship of the Ring | 3 |
| 797 | The Lord of the Rings: The Two Towers | 3 |
| 2055 | The Avengers | 3 |
| 2232 | Hansel & Gretel: Witch Hunters | 3 |
| 3390 | The King's Speech | 3 |
| 82 | Pulp Fiction | 2 |
| 598 | Schindler's List | 2 |
| 710 | Star Wars: Episode V - The Empire Strikes Back | 2 |

Cloud Atlas、三部《指环王》系列电影等七部电影各关联 3 位制片人，是本数据集的最高值。通过两组聚合查询可以分别从人物和电影角度理解关系网络。两组前十结果均与 Python 对原始 CSV 的独立统计逐行一致。

## 七、实验总结

本实验完成 TuGraph 部署与登录、属性图模型建立、数据导入、增删改查和聚合查询。删除临时测试数据后重新核对，库中仍有 665 个人物节点、54 个电影节点和 60 条制片关系，节点总数为 719。实验表明，借助 Cypher 模式匹配与聚合函数，可以在属性图中便捷地完成关联数据管理及统计分析。

## 复现实验与配套文件

- `04_实验代码/`：数据清洗、Schema 配置、导入、查询、客户端与验证脚本。
- `03_部署与配置/`：原实验的 Docker 部署脚本。
- `05_查询结果/`：核心 Cypher 查询及统计结果。
- `07_实验记录/`：环境、数据处理、导入和结果说明。

原始 movie.csv、person.csv、produce.csv 来自课堂资料；本仓库不重复公开分发课程原始数据。复现时将自己的合法课程数据放在 `01_原始数据/` 中，按部署记录配置 TuGraph 4.5.2。实际管理员密码存放在本地，不纳入版本控制。请在独立测试图中运行增删改查脚本。

已发布的报告：[CSDN](https://blog.csdn.net/m0_65225465/article/details/173148444)。
