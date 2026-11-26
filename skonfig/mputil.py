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


def mp_pool_run(func, args=None, kwargs=None, *, jobs=None, return_values=False):
    """Run func in jobs parallel jobs for every args/kwargs pair supplied.

    :param func: the function
    :type func: callable
    :param args: the args to pass to the func invocation
    :type args: Iterable[Any]
    :param kwargs: the kwargs to pass to the func invocation
    :type kwargs: Iterable[Dict[String, Any]]
    :param jobs: the number of parallel jobs
    :type jobs: int
    :param return_values: whether to return the return values of the functions
    :type return_values: bool
    :return: the results, one element for every func invocation
    :rtype: List[Any]
    """
    if args and kwargs:
        fargs = zip(args, kwargs)
    elif args:
        fargs = zip(args, itertools.repeat({}))
    elif kwargs:
        fargs = zip(itertools.repeat(()), kwargs)
    else:
        return ([] if return_values else None)

    fargs = list(fargs)
    # special case if just one element, run directly
    if len(fargs) == 1:
        (a, k) = fargs[0]
        result = func(*a, **k)
        return ([result] if return_values else None)

    with cf.ThreadPoolExecutor(jobs) as executor:
        try:
            futures = [executor.submit(func, *a, **k) for (a, k) in fargs]
            if return_values:
                return [f.result() for f in futures]
            else:
                cf.wait(futures, return_when=cf.ALL_COMPLETED)
                return
        except KeyboardInterrupt:
            mp_sig_handler(signal.SIGINT, None)
            raise


def mp_pool_map(func, args=None, kwargs=None, *, jobs=None):
    """Run func in jobs parallel jobs for every args/kwargs pair supplied.

    :param func: the function
    :type func: callable
    :param args: the args to pass to the func invocation
    :type args: Iterable[Any]
    :param kwargs: the kwargs to pass to the func invocation
    :type kwargs: Iterable[Dict[String, Any]]
    :param jobs: the number of parallel jobs
    :type jobs: int
    :return: the results, one element for every func invocation
    :rtype: List[Any]
    """
    return mp_pool_run(func, args, kwargs, jobs=jobs, return_values=True)
