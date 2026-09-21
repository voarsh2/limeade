"""
"Mutating" is the fun part: Being able to reload modules is nice and all, but
what makes Limeade special is that it can redefine functions which are already
registered as callbacks and modify classes which already have some instances
running around.

Mutating takes advantage of the mutability of Python class types and function
objects in order to change their behavior without having to replace them. This
is fantastic because it doesn't even break `is`! If a function is currently
being called while mutation redefines its code, this is fine too. The
redefinition only affects subsequent calls to the function.

To mutate classes, we hook the `builtins.__build_class__` function, which is
invoked by the `class ...:` statement under the hood. Our hook finds the old
definition of the class and mutates it, then returns the mutated version.

To mutate functions, more finesse is required. If the function is part of a
class, the class mutator takes care of it. If the function is loose in the
namespace of the module, we resolve it when the refreshing code gives us a
before-and-after comparison to mutate.
"""

import builtins
import types

__all__ = ['ClassHook', 'mutate_functions', 'mutate_class']


def _can_mutate_function(old_func, new_func):
    """Return whether replacing ``old_func``'s code preserves its closure."""
    if not old_func.__closure__ and not new_func.__closure__:
        return True

    return (
        old_func.__closure__
        and new_func.__closure__
        and old_func.__code__.co_freevars == ('__class__',)
        and new_func.__code__.co_freevars == ('__class__',)
    )


def mutate_functions(old_ns, new_ns):
    """
    Given two namespaces (dicts), look for matching functions and mutate the
    old functions to match the new ones.

    The old function object is placed in new_ns, overwriting the new function.
    """

    # TODO: Identify by more than just __qualname__ in case of name change.
    # Limitation: qualified-name matching does not track renames safely.

    def func_filter(x):
        return isinstance(x, types.FunctionType)

    old_funcs = {}
    for f in filter(func_filter, old_ns.values()):
        old_funcs[f.__qualname__] = f

    for name, f in tuple((name, value)
                         for name, value in new_ns.items()
                         if func_filter(value)):
        old_f = old_funcs.get(f.__qualname__)

        if old_f is None:
            # There is no old function; let the new one take precedence
            continue

        if not _can_mutate_function(old_f, f):
            # Arbitrary closure cells cannot be transferred safely.
            # TODO: Support compatible closure-cell migration beyond __class__.
            continue

        old_f.__code__ = f.__code__
        new_ns[name] = old_f


def mutate_class(cls, new_ns, new_bases):
    """
    Mutate a given class (`cls`) with the new namespace and bases.
    """

    if cls.__dict__.get('__slots__') != new_ns.get('__slots__'):
        return False

    mutate_functions(cls.__dict__, new_ns)

    for k, v in new_ns.items():
        if (isinstance(v, types.FunctionType) and v.__closure__
                and v is not cls.__dict__.get(k)):
            # Class-body closures (notably zero-argument super()) capture the
            # transient class created while executing the new body.
            continue
        setattr(cls, k, v)

    return True


class ClassHook:
    """
    This is a context manager (use it with `with`) that hooks the
    `builtins.__build_class__` function to cause classes to be mutated rather
    than redefined.

    It needs a list/tuple of old classes to consider for mutation. The mutation
    system picks the most similar class to mutate, falling back to redefinition
    if none are sufficiently similar.
    """

    __old_build_class = None
    __active = []

    def __init__(self, old_classes):
        self.old_classes = old_classes

    def __mutate(self, ns, bases):
        """
        Attempt to find a class to mutate and mutate it.

        Returns the original class, or None if nothing suitable was found.
        """

        # TODO: Identify by more than just __qualname__ in case of name change.
        # Limitation: qualified-name matching does not track renames safely.
        for cls in self.old_classes:
            if (cls.__qualname__ == ns.get('__qualname__')
                    and cls.__bases__ == (bases or (object,))):
                if mutate_class(cls, ns, bases):
                    return cls

    # Context manager stuff
    def __enter__(self):
        if not self.__active:
            self.__hook()

        self.__active.insert(0, self)

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.__active.remove(self)

        if not self.__active:
            self.__unhook()

    # __build_class__ hook below

    @classmethod
    def __try_mutate(cls, func, name, bases, kwargs):
        if func.__closure__:
            # Not safe to mutate closure-classes
            # TODO: Determine whether a closure-class can be staged safely.
            return

        metaclass = kwargs.get('metaclass')
        if metaclass is not None or any(type(base) is not type for base in bases):
            # TODO: Support metaclasses without executing their body twice.
            # Custom metaclasses deliberately fall back to normal creation.
            return

        old_classes = [
            instance.__find_class(func.__qualname__)
            for instance in cls.__active
        ]
        old_classes = [old_class for old_class in old_classes
                       if old_class is not None]
        if not old_classes:
            return

        expected_bases = bases or (object,)
        if any(old_class.__bases__ != expected_bases
               for old_class in old_classes):
            return

        if any(old_class.__dict__.get('__slots__') is not None
               for old_class in old_classes):
            return

        if '__slots__' in func.__code__.co_names:
            return

        metaclass = type

        ns = metaclass.__prepare__(name, bases, **kwargs)

        exec(func.__code__, func.__globals__, ns)

        for instance in cls.__active:
            obj = instance.__mutate(ns, bases)
            if obj:
                return obj

    def __find_class(self, qualname):
        for cls in self.old_classes:
            if cls.__qualname__ == qualname:
                return cls

    @classmethod
    def __build_class(cls, func, name, *bases, **kwargs):
        obj = cls.__try_mutate(func, name, bases, kwargs)
        if obj:
            return obj

        return cls.__old_build_class(func, name, *bases, **kwargs)

    @classmethod
    def __hook(cls):
        assert cls.__old_build_class is None

        builtins.__build_class__, cls.__old_build_class = \
            (cls.__build_class, builtins.__build_class__)

    @classmethod
    def __unhook(cls):
        assert builtins.__build_class__ == cls.__build_class

        builtins.__build_class__, cls.__old_build_class = \
            (cls.__old_build_class, None)
