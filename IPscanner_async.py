"""
Требования: Python 3.7 и выше.
Никаких дополнительных библиотек не требуется.

Скрипт запрашивает начальный IP-адрес и количество IP-адресов
для проверка на ping, начиная с начального.
Ожидает ответ на 1 ping.
Результат выводится в виде таблицы.
Пример:

Введите начальный IP-адрес или q для выхода: 209.85.233.125
Введите количество хостов для проверки или q для выхода: 10

-------------------------------------
|    Reachable    |   Unreachable   |
-------------------------------------
| 209.85.233.126  | 209.85.233.125  |
| 209.85.233.128  | 209.85.233.127  |
| 209.85.233.129  | 209.85.233.130  |
| 209.85.233.132  | 209.85.233.131  |
| 209.85.233.133  |                 |
| 209.85.233.134  |                 |
-------------------------------------

Для выхода нажмите Enter...


Скрипт должен работать на Windows, Linux и Mac OS, так как проверяет тип платформы
и передаёт в команду ping соответствующий ключ для количества пингов:
-n - для Windows
-с - для Linux и Mac OS

P.S. На Windows при пинге хостов в локальной сети скрипт выдаёт некорректный результат,
так как сама Windows выдаёт одинаковый успешный результат для доступных и недоступных хостов
в локальной сети.
"""

import asyncio
import ipaddress
import os
import subprocess
from typing import Dict, Iterator, List, Union

# Количество пингов каждого хоста для проверки доступности
ping_count = '1'

# Константы для ключей в словаре с результатами пингов
REACHABLE = "Reachable"
UNREACHABLE = "Unreachable"


###############################################################################
#                           Вспомогательные функции                           #
###############################################################################
def get_count_flag() -> str:
    """
    Функция возвращает ключ для количества пингов
    в зависимости от ОС (None - если тип ОС неизвестен скрипту):
    -n - для Windows
    -с - для Linux и Mac OS
    """
    count_flag = None
    if os.name == "nt":
        count_flag = "-n"
    elif os.name == "posix":
        count_flag = "-c"

    return count_flag


def is_ipaddr(ipaddr: str) -> bool:
    """
    Проверка, является ли переданный аргумент 'ipaddr'
    корректным IP-адресом или нет
    """
    try:
        ipaddress.ip_address(ipaddr)
        return True
    except ValueError:
        return False


def get_start_addr() -> Union[str, None]:
    """
    Функция запрашивает у пользователя начальный IP-адрес,
    возвращает начальный IP-адрес в виде строки или None
    """
    start_ipaddr = input("Введите начальный IP-адрес или q для выхода: ")

    while start_ipaddr != "q":
        if not is_ipaddr(start_ipaddr):
            print()
            print("Вы ввели некорректный IP-адрес")
            start_ipaddr = input("Введите начальный IP-адрес или q для выхода: ")
        else:
            break

    if start_ipaddr == "q":
        return None
    else:
        return start_ipaddr


def get_num_hosts():
    """
    Функция возвращает число хостов для пинга или None
    """
    num_hosts: str = input("Введите количество хостов для проверки или q для выхода: ")

    while num_hosts != "q":
        if not num_hosts.isdigit():
            print()
            print("Вы ввели не число")
            num_hosts = input("Введите количество хостов или q для выхода: ")
        else:
            break

    if num_hosts == "q":
        return None
    else:
        return int(num_hosts)    


###############################################################################
#            Асинхронная функция, выполняющая ping одного хоста               #
###############################################################################

async def ping_host(
        host: str,
        count_flag: str,
        ping_count: str) -> Union[int, None]:
    process = await asyncio.create_subprocess_exec('ping', host, count_flag, ping_count, stdout=asyncio.subprocess.DEVNULL)
    await process.wait()
    return process.returncode



###############################################################################
#          Асинхронная функция, выполняющая ping всех хостов из списка        #
###############################################################################
async def ping_all(ipaddrs_list: List[str]) -> Dict[str, List[str]]:
    """
    Функция пингует IP-адреса из ipaddrs_list,
    возвращает словарь вида {host: ping_result}
    """

    count_flag = get_count_flag()

    ping_tasks = []

    # Создаём список задач
    for host in ipaddrs_list:
        ping_tasks.append(asyncio.create_task(ping_host(host, count_flag, ping_count)))

    # Дожидаемся результатов всех пингов
    ping_results = await asyncio.gather(*ping_tasks)

    # Список доступных адресов в виде строк
    reachable_list = []

    # Список недоступных адресов в виде строк
    unreacheable_list = []

    hosts_ping_results = {
        REACHABLE: reachable_list,
        UNREACHABLE: unreacheable_list
    }


    for host, result in zip(ipaddrs_list, ping_results):
        if result == 0:
            hosts_ping_results[REACHABLE].append(host)
        else:
            hosts_ping_results[UNREACHABLE].append(host)

    return hosts_ping_results


###############################################################################
#                             tab_print function                              #
###############################################################################
def tab_print(hosts_ping_results: Dict[str, List]) -> None:
    """
    Функция распечатывает результат проверки хостов в виде таблицы
    """

    print()  # Для отделения пустой строкой
    print("-------------------------------------")
    print("|    Reachable    |   Unreachable   |")
    print("-------------------------------------")

    # Определяем, каких IP-адресов больше
    # Если длины списков одинаковые, то max_list останется пустым
    max_list = []

    if len(hosts_ping_results[REACHABLE]) >= len(hosts_ping_results[UNREACHABLE]):
        min_num = len(hosts_ping_results[UNREACHABLE])
        max_list = hosts_ping_results[REACHABLE]
        print_flag = 1
    elif len(hosts_ping_results[REACHABLE]) < len(hosts_ping_results[UNREACHABLE]):
        min_num = len(hosts_ping_results[REACHABLE])
        max_list = hosts_ping_results[UNREACHABLE]
        print_flag = 2


    for i in range(min_num):
        print(
            f"| {hosts_ping_results[REACHABLE][i].ljust(15)} | {hosts_ping_results[UNREACHABLE][i].ljust(15)} |"
        )

    if max_list:
        for i in range(min_num, len(max_list)):
            if print_flag == 1:
                print(
                    f'| {hosts_ping_results[REACHABLE][i].ljust(15)} | {" " * 15} |'
                )
            elif print_flag == 2:
                print(
                    f'| {" " * 15} | {hosts_ping_results[UNREACHABLE][i].ljust(15)} |'
                )

    print("-------------------------------------")
    print()  # Для отделения пустой строкой


###############################################################################
#                               Main function                                 #
###############################################################################
async def main() -> Union[Dict[str, List[str]], None]:

    # Запрашиваем у пользователя начальный IP-адрес
    start_addr = get_start_addr()
    if start_addr is None:
        print("IP-адрес не был получен")
        # print("Выход")
        return None
    else:
        # Преобразуем start_addr из строки в объект IPv4 или IPv6
        start_addr = ipaddress.ip_address(start_addr)

    # Запрашиваем у пользователя количество хостов для пинга
    num_hosts = get_num_hosts()
    if num_hosts is None:
        print("Количество хостов не было получено")
        # print("Выход")
        return None

    # Получаем флаг для команды пинг ('-n' или '-c' - зависит от ОС)
    count_flag = get_count_flag()
    if count_flag is None:
        print("Неизвестная ОС")
        # print("Выход")
        return None

    # Создаём список объектов IP-адресов для проверки
    hosts_list = [str(start_addr + i) for i in range(num_hosts)]

    # Асинхронно запускаем пинг на все хосты
    hosts_ping_results = await ping_all(hosts_list)

    # Распечатываем результаты пингов
    tab_print(hosts_ping_results)
    

###############################################################################
#                                   Run part                                  #
###############################################################################
if __name__ == "__main__":
    asyncio.run(main())
    input("Для выхода нажмите Enter...")
