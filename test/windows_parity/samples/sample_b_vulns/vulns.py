"""Sample B — intentional vulnerabilities (parity fixture).

Each construct is a well-known Semgrep trigger. The finding set (rule id, line,
message) is a function of the rules + this file's bytes, not the OS — so Windows
and Linux must report the same findings (only absolute paths differ).

NOT runnable production code; do not import.
"""

import os
import pickle
import sqlite3
import subprocess

import yaml


def use_eval(expr):
    return eval(expr)  # eval-detected


def use_exec(code):
    exec(code)  # exec-detected


def use_shell(cmd):
    subprocess.run(cmd, shell=True)  # subprocess-shell-true


def use_pickle(data):
    return pickle.loads(data)  # avoid-pickle


def use_yaml(text):
    return yaml.load(text)  # avoid-unsafe-yaml-load


def sql_injection(conn: sqlite3.Connection, user_id):
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE id = '%s'" % user_id)  # sql injection
    return cur.fetchall()


def path_traversal(filename):
    base = "/var/data/"
    return open(base + filename).read()  # path traversal
