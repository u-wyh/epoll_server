# epoll_server

一个用 C++17 实现的 Linux TCP Echo 服务。它用 epoll 管理套接字，按换行解析消息，并统计收发速率。项目附带并发客户端、线程池和日志配置。

## 运行演示

在 Debian 或 Ubuntu 上安装依赖并编译：

```sh
sudo apt-get install g++ make nlohmann-json3-dev
make
python3 tests/smoke.py ./server
```

测试会在本机临时启动服务，发送带换行的消息并检查回显。手动运行可用 `./server`，`./client` 是并发压测入口，适合在本地验证服务端吞吐。结束手动演示时用 Ctrl+C 停止服务端。

| 位置 | 内容 |
| --- | --- |
| [src/server.cpp](src/server.cpp) | epoll 事件循环、线程池、日志与配置管理 |
| [src/client.cpp](src/client.cpp) | 并发压测客户端 |
| [config.json](config.json) | 工作线程数和日志级别 |
| [tests/smoke.py](tests/smoke.py) | 本机 TCP 回显冒烟测试 |
| [Dockerfile](Dockerfile) | 容器构建入口 |

服务端监听 8080 端口，运行日志 `server.log` 由服务端生成。

运行冒烟测试前应确保本机 8080 端口空闲。
