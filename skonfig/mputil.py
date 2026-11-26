# -*- coding: utf-8 -*-
#
# 2016-2017 Darko Poljak (darko.poljak at gmail.com)
# 2026 Dennis Camera (dennis.camera at riiengineering.ch)
#
# This file is part of skonfig.
#
# skonfig is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# skonfig is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with skonfig. If not, see <http://www.gnu.org/licenses/>.
#

import concurrent.futures as cf
import itertools
import os
import signal

import skonfig.logging

__all__ = ("MPPool",)

_logger = skonfig.logging.getLogger(__name__)


def consume(it):
    try:
        while True:
            next(it)
    except StopIteration:
        return


def mp_sig_handler(signum, frame):
    _logger.trace("signal %s, SIGKILL whole process group", signum)
    os.killpg(os.getpgrp(), signal.SIGKILL)


class MPPool:
    def __init__(self, workers=1):
        self.workers = workers
        if workers > 1:
            self.pool = cf.ThreadPoolExecutor(max_workers=workers)
            self._exec_impl = self._exec_parallel
        else:
            self.pool = None
            self._exec_impl = self._exec_seq

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.pool is not None:
            self.pool.shutdown(wait=True)
        return False

    def _exec_seq(self, func, fargs, *, return_values=False):
        results = (func(*a, **k) for (a, k) in fargs)
        if return_values:
            return list(results)
        else:
            consume(results)
            return

    def _exec_parallel(self, func, fargs, *, return_values=False):
        try:
            futures = [self.pool.submit(func, *a, **k) for (a, k) in fargs]
            if return_values:
                return [f.result() for f in futures]
            else:
                cf.wait(futures, return_when=cf.ALL_COMPLETED)
                return
        except KeyboardInterrupt:
            mp_sig_handler(signal.SIGINT, None)
            raise

    def _exec(self, func, args=None, kwargs=None, *, return_values=False):
        if args and kwargs:
            fargs = list(zip(args, kwargs))
        elif args:
            fargs = list(zip(args, itertools.repeat({})))
        elif kwargs:
            fargs = list(zip(itertools.repeat(()), kwargs))
        else:
            fargs = []

        if not fargs:
            return ([] if return_values else None)

        # special case if just one element, run directly
        if len(fargs) == 1:
            (a, k) = fargs[0]
            result = func(*a, **k)
            return ([result] if return_values else None)

        return self._exec_impl(func, fargs, return_values=return_values)

    def exec(self, func, args=None, kwargs=None):
        """Run func in jobs parallel jobs for every args/kwargs pair supplied.

        :param func: the function
        :type func: callable
        :param args: the args to pass to the func invocation
        :type args: Iterable[Any]
        :param kwargs: the kwargs to pass to the func invocation
        :type kwargs: Iterable[Dict[String, Any]]
        :return: None
        """
        return self._exec(func, args, kwargs, return_values=False)

    def map(self, func, args=None, kwargs=None):
        """Run func in jobs parallel jobs for every args/kwargs pair supplied.

        :param func: the function
        :type func: callable
        :param args: the args to pass to the func invocation
        :type args: Iterable[Any]
        :param kwargs: the kwargs to pass to the func invocation
        :type kwargs: Iterable[Dict[String, Any]]
        :return: the results, one element for every func invocation
        :rtype: List[Any]
        """
        return self._exec(func, args, kwargs, return_values=True)
