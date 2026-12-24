/* SPDX-License-Identifier: GPL-3.0-or-later
 * Pinned SDT source amalgamation for the offline sound adapter.
 * Mechanical expansion of the previously bundled sources, no DSP changes.
 * SDT attribution/license: AUTHORS.txt, LICENSE.txt and COPYING.txt beside this file.
 * json-parser/LICENSE
 * 
 *   Copyright (C) 2012-2021 the json-parser authors  All rights reserved.
 * 
 *   Redistribution and use in source and binary forms, with or without
 *   modification, are permitted provided that the following conditions
 *   are met:
 * 
 *   1. Redistributions of source code must retain the above copyright
 *      notice, this list of conditions and the following disclaimer.
 * 
 *   2. Redistributions in binary form must reproduce the above copyright
 *      notice, this list of conditions and the following disclaimer in the
 *      documentation and/or other materials provided with the distribution.
 * 
 *   THIS SOFTWARE IS PROVIDED BY THE AUTHOR AND CONTRIBUTORS ``AS IS'' AND
 *   ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
 *   IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
 *   ARE DISCLAIMED.  IN NO EVENT SHALL THE AUTHOR OR CONTRIBUTORS BE LIABLE
 *   FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
 *   DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS
 *   OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION)
 *   HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT
 *   LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY
 *   OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF
 *   SUCH DAMAGE.
 * json-parser/AUTHORS
 * All contributors arranged by first commit:
 * 
 * James McLaughlin
 * Alex Gartrell
 * Peter Scott
 * Mathias Kaerlev
 * Emiel Mols
 * Czarek Tomczak
 * Nicholas Braden
 * Ivan Kozub
 * Árpád Goretity
 * Igor Gnatenko
 * Haïkel Guémar
 * Tobias Waldekranz
 * Patrick Donnelly
 * Wilmer van der Gaast
 * Jin Wei
 * François Cartegnie
 * Matthijs Boelstra
 * Richard Selneck
 * Dimitri Papadopoulos Orfanos
 * Israël Hallé
 * Ivan Romanov
 * Marco Tiraboschi
 * json-builder/LICENSE
 * 
 *   Copyright (C) 2014 James McLaughlin.  All rights reserved.
 *  
 *   Redistribution and use in source and binary forms, with or without
 *   modification, are permitted provided that the following conditions
 *   are met:
 *  
 *   1. Redistributions of source code must retain the above copyright
 *      notice, this list of conditions and the following disclaimer.
 *  
 *   2. Redistributions in binary form must reproduce the above copyright
 *      notice, this list of conditions and the following disclaimer in the
 *      documentation and/or other materials provided with the distribution.
 *  
 *   THIS SOFTWARE IS PROVIDED BY THE AUTHOR AND CONTRIBUTORS ``AS IS'' AND
 *   ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
 *   IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
 *   ARE DISCLAIMED.  IN NO EVENT SHALL THE AUTHOR OR CONTRIBUTORS BE LIABLE
 *   FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
 *   DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS
 *   OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION)
 *   HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT
 *   LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY
 *   OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF
 *   SUCH DAMAGE.
 * 
 * json-builder/AUTHORS
 * All contributors arranged by first commit:
 * 
 * James McLaughlin <http://github.com/udp>
 * Josh DeWitt <http://github.com/chessami92>
 * Marcel Meulemans <http://github.com/marcelmeulemans>
 * 
 * 
 * 
 */

/* Upstream source: json-builder/json-builder.c */
#line 1 "json-builder/json-builder.c"

/* vim: set et ts=3 sw=3 sts=3 ft=c:
 *
 * Copyright (C) 2014 James McLaughlin.  All rights reserved.
 * https://github.com/udp/json-builder
 *
 * Redistribution and use in source and binary forms, with or without
 * modification, are permitted provided that the following conditions
 * are met:
 *
 * 1. Redistributions of source code must retain the above copyright
 *   notice, this list of conditions and the following disclaimer.
 *
 * 2. Redistributions in binary form must reproduce the above copyright
 *   notice, this list of conditions and the following disclaimer in the
 *   documentation and/or other materials provided with the distribution.
 *
 * THIS SOFTWARE IS PROVIDED BY THE AUTHOR AND CONTRIBUTORS ``AS IS'' AND
 * ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
 * IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
 * ARE DISCLAIMED.  IN NO EVENT SHALL THE AUTHOR OR CONTRIBUTORS BE LIABLE
 * FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
 * DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS
 * OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION)
 * HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT
 * LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY
 * OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF
 * SUCH DAMAGE.
 */

/* Upstream source: json-builder/json-builder.h */
#line 1 "json-builder/json-builder.h"

/* vim: set et ts=3 sw=3 sts=3 ft=c:
 *
 * Copyright (C) 2014 James McLaughlin.  All rights reserved.
 * https://github.com/udp/json-builder
 *
 * Redistribution and use in source and binary forms, with or without
 * modification, are permitted provided that the following conditions
 * are met:
 *
 * 1. Redistributions of source code must retain the above copyright
 *   notice, this list of conditions and the following disclaimer.
 *
 * 2. Redistributions in binary form must reproduce the above copyright
 *   notice, this list of conditions and the following disclaimer in the
 *   documentation and/or other materials provided with the distribution.
 *
 * THIS SOFTWARE IS PROVIDED BY THE AUTHOR AND CONTRIBUTORS ``AS IS'' AND
 * ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
 * IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
 * ARE DISCLAIMED.  IN NO EVENT SHALL THE AUTHOR OR CONTRIBUTORS BE LIABLE
 * FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
 * DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS
 * OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION)
 * HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT
 * LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY
 * OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF
 * SUCH DAMAGE.
 */

#ifndef _JSON_BUILDER_H
#define _JSON_BUILDER_H

/* Requires json.h from json-parser
 * https://github.com/udp/json-parser
 */

/* Upstream source: json-parser/json.h */
#line 1 "json-parser/json.h"

/* vim: set et ts=3 sw=3 sts=3 ft=c:
 *
 * Copyright (C) 2012-2021 the json-parser authors  All rights reserved.
 * https://github.com/json-parser/json-parser
 *
 * Redistribution and use in source and binary forms, with or without
 * modification, are permitted provided that the following conditions
 * are met:
 *
 * 1. Redistributions of source code must retain the above copyright
 *   notice, this list of conditions and the following disclaimer.
 *
 * 2. Redistributions in binary form must reproduce the above copyright
 *   notice, this list of conditions and the following disclaimer in the
 *   documentation and/or other materials provided with the distribution.
 *
 * THIS SOFTWARE IS PROVIDED BY THE AUTHOR AND CONTRIBUTORS ``AS IS'' AND
 * ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
 * IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
 * ARE DISCLAIMED.  IN NO EVENT SHALL THE AUTHOR OR CONTRIBUTORS BE LIABLE
 * FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
 * DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS
 * OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION)
 * HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT
 * LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY
 * OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF
 * SUCH DAMAGE.
 */

#ifndef _JSON_H
#define _JSON_H

#ifndef json_char
   #define json_char char
#endif

#ifndef json_int_t
   #undef JSON_INT_T_OVERRIDDEN
   #if defined(_MSC_VER)
      #define json_int_t __int64
   #elif (defined(__STDC_VERSION__) && __STDC_VERSION__ >= 199901L) || (defined(__cplusplus) && __cplusplus >= 201103L)
      /* C99 and C++11 */
      #include <stdint.h>
      #define json_int_t int_fast64_t
   #else
      /* C89 */
      #define json_int_t long
   #endif
#else
   #define JSON_INT_T_OVERRIDDEN 1
#endif

#include <stddef.h>

#ifdef __cplusplus

   #include <string.h>

   extern "C"
   {

#endif

typedef struct
{
   unsigned long max_memory;  /* should be size_t, but would modify the API */
   int settings;

   /* Custom allocator support (leave null to use malloc/free)
    */

   void * (* mem_alloc) (size_t, int zero, void * user_data);
   void (* mem_free) (void *, void * user_data);

   void * user_data;  /* will be passed to mem_alloc and mem_free */

   size_t value_extra;  /* how much extra space to allocate for values? */

} json_settings;

#define json_enable_comments  0x01

typedef enum
{
   json_none,
   json_object,
   json_array,
   json_integer,
   json_double,
   json_string,
   json_boolean,
   json_null

} json_type;

extern const struct _json_value json_value_none;

typedef struct _json_object_entry
{
    json_char * name;
    unsigned int name_length;

    struct _json_value * value;

} json_object_entry;

typedef struct _json_value
{
   struct _json_value * parent;

   json_type type;

   union
   {
      int boolean;
      json_int_t integer;
      double dbl;

      struct
      {
         unsigned int length;
         json_char * ptr; /* null terminated */

      } string;

      struct
      {
         unsigned int length;

         json_object_entry * values;

         #if defined(__cplusplus)
         json_object_entry * begin () const
         {  return values;
         }
         json_object_entry * end () const
         {  return values + length;
         }
         #endif

      } object;

      struct
      {
         unsigned int length;
         struct _json_value ** values;

         #if defined(__cplusplus)
         _json_value ** begin () const
         {  return values;
         }
         _json_value ** end () const
         {  return values + length;
         }
         #endif

      } array;

   } u;

   union
   {
      struct _json_value * next_alloc;
      void * object_mem;

   } _reserved;

   #ifdef JSON_TRACK_SOURCE

      /* Location of the value in the source JSON
       */
      unsigned int line, col;

   #endif


   /* Some C++ operator sugar */

   #ifdef __cplusplus

      public:

         inline _json_value ()
         {  memset (this, 0, sizeof (_json_value));
         }

         inline const struct _json_value &operator [] (int index) const
         {
            if (type != json_array || index < 0
                     || ((unsigned int) index) >= u.array.length)
            {
               return json_value_none;
            }

            return *u.array.values [index];
         }

         inline const struct _json_value &operator [] (const char * index) const
         {
            if (type != json_object)
               return json_value_none;

            for (unsigned int i = 0; i < u.object.length; ++ i)
               if (!strcmp (u.object.values [i].name, index))
                  return *u.object.values [i].value;

            return json_value_none;
         }

         inline operator const char * () const
         {
            switch (type)
            {
               case json_string:
                  return u.string.ptr;

               default:
                  return "";
            };
         }

         inline operator json_int_t () const
         {
            switch (type)
            {
               case json_integer:
                  return u.integer;

               case json_double:
                  return (json_int_t) u.dbl;

               default:
                  return 0;
            };
         }

         inline operator bool () const
         {
            if (type != json_boolean)
               return false;

            return u.boolean != 0;
         }

         inline operator double () const
         {
            switch (type)
            {
               case json_integer:
                  return (double) u.integer;

               case json_double:
                  return u.dbl;

               default:
                  return 0;
            };
         }

   #endif

} json_value;

json_value * json_parse (const json_char * json,
                         size_t length);

#define json_error_max 128
json_value * json_parse_ex (json_settings * settings,
                            const json_char * json,
                            size_t length,
                            char * error);

void json_value_free (json_value *);


/* Not usually necessary, unless you used a custom mem_alloc and now want to
 * use a custom mem_free.
 */
void json_value_free_ex (json_settings * settings,
                         json_value *);


#ifdef __cplusplus
   } /* extern "C" */
#endif

#endif

#line 37 "json-builder/json-builder.h"


#ifdef __cplusplus
extern "C"
{
#endif

/* IMPORTANT NOTE:  If you want to use json-builder functions with values
 * allocated by json-parser as part of the parsing process, you must pass
 * json_builder_extra as the value_extra setting in json_settings when
 * parsing.  Otherwise there will not be room for the extra state and
 * json-builder WILL invoke undefined behaviour.
 *
 * Also note that unlike json-parser, json-builder does not currently support
 * custom allocators (for no particular reason other than that it doesn't have
 * any settings or global state.)
 */
extern const size_t json_builder_extra;


/*** Arrays
 ***
 * Note that all of these length arguments are just a hint to allow for
 * pre-allocation - passing 0 is fine.
 */
json_value * json_array_new (size_t length);
json_value * json_array_push (json_value * array, json_value *);


/*** Objects
 ***/
json_value * json_object_new (size_t length);

json_value * json_object_push (json_value * object,
                               const json_char * name,
                               json_value *);

/* Same as json_object_push, but doesn't call strlen() for you.
 */
json_value * json_object_push_length (json_value * object,
                                      unsigned int name_length, const json_char * name,
                                      json_value *);

/* Same as json_object_push_length, but doesn't copy the name buffer before
 * storing it in the value.  Use this micro-optimisation at your own risk.
 */
json_value * json_object_push_nocopy (json_value * object,
                                      unsigned int name_length, json_char * name,
                                      json_value *);

/* Merges all entries from objectB into objectA and destroys objectB.
 */
json_value * json_object_merge (json_value * objectA, json_value * objectB);

/* Sort the entries of an object based on the order in a prototype object.
 * Helpful when reading JSON and writing it again to preserve user order.
 */
void json_object_sort (json_value * object, json_value * proto);



/*** Strings
 ***/
json_value * json_string_new (const json_char *);
json_value * json_string_new_length (unsigned int length, const json_char *);
json_value * json_string_new_nocopy (unsigned int length, json_char *);


/*** Everything else
 ***/
json_value * json_integer_new (json_int_t);
json_value * json_double_new (double);
json_value * json_boolean_new (int);
json_value * json_null_new (void);


/*** Serializing
 ***/
#define json_serialize_mode_multiline     0
#define json_serialize_mode_single_line   1
#define json_serialize_mode_packed        2

#define json_serialize_opt_CRLF                    (1 << 1)
#define json_serialize_opt_pack_brackets           (1 << 2)
#define json_serialize_opt_no_space_after_comma    (1 << 3)
#define json_serialize_opt_no_space_after_colon    (1 << 4)
#define json_serialize_opt_use_tabs                (1 << 5)

typedef struct json_serialize_opts
{
   int mode;
   int opts;
   int indent_size;

} json_serialize_opts;


/* Returns a length in characters that is at least large enough to hold the
 * value in its serialized form, including a null terminator.
 */
size_t json_measure (const json_value *);
size_t json_measure_ex (const json_value *, json_serialize_opts);


/* Serializes a JSON value into the buffer given (which must already be
 * allocated with a length of at least json_measure(value, opts))
 */
void json_serialize (json_char * buf, const json_value *);
void json_serialize_ex (json_char * buf, const json_value *, json_serialize_opts);


/*** Cleaning up
 ***/
void json_builder_free (json_value *);

#ifdef __cplusplus
}
#endif

#endif




#line 31 "json-builder/json-builder.c"


#include <string.h>
#include <assert.h>
#include <stdlib.h>
#include <stdio.h>

#ifdef _MSC_VER
    #define snprintf _snprintf
#endif

static const json_serialize_opts default_opts =
{
   json_serialize_mode_single_line,
   0,
   3  /* indent_size */
};

typedef struct json_builder_value
{
   json_value value;

   int is_builder_value;

   size_t additional_length_allocated;
   size_t length_iterated;

} json_builder_value;

static int builderize (json_value * value)
{
   if (((json_builder_value *) value)->is_builder_value)
      return 1;
   
   if (value->type == json_object)
   {
      unsigned int i;

      /* Values straight out of the parser have the names of object entries
       * allocated in the same allocation as the values array itself.  This is
       * not desirable when manipulating values because the names would be easy
       * to clobber.
       */
      for (i = 0; i < value->u.object.length; ++ i)
      {
         json_char * name_copy;
         json_object_entry * entry = &value->u.object.values [i];

         if (! (name_copy = (json_char *) malloc ((entry->name_length + 1) * sizeof (json_char))))
            return 0;

         memcpy (name_copy, entry->name, entry->name_length + 1);
         entry->name = name_copy;
      }
   }

   ((json_builder_value *) value)->is_builder_value = 1;

   return 1;
}

const size_t json_builder_extra = sizeof(json_builder_value) - sizeof(json_value);

/* These flags are set up from the opts before serializing to make the
 * serializer conditions simpler.
 */
const int f_spaces_around_brackets = (1 << 0);
const int f_spaces_after_commas    = (1 << 1);
const int f_spaces_after_colons    = (1 << 2);
const int f_tabs                   = (1 << 3);

static int get_serialize_flags (json_serialize_opts opts)
{
   int flags = 0;

   if (opts.mode == json_serialize_mode_packed)
      return 0;

   if (opts.mode == json_serialize_mode_multiline)
   {
      if (opts.opts & json_serialize_opt_use_tabs)
         flags |= f_tabs;
   }
   else
   {
      if (! (opts.opts & json_serialize_opt_pack_brackets))
         flags |= f_spaces_around_brackets;

      if (! (opts.opts & json_serialize_opt_no_space_after_comma))
         flags |= f_spaces_after_commas;
   }

   if (! (opts.opts & json_serialize_opt_no_space_after_colon))
      flags |= f_spaces_after_colons;

   return flags;
}

json_value * json_array_new (size_t length)
{
    json_value * value = (json_value *) calloc (1, sizeof (json_builder_value));

    if (!value)
       return NULL;

    ((json_builder_value *) value)->is_builder_value = 1;

    value->type = json_array;

    if (! (value->u.array.values = (json_value **) malloc (length * sizeof (json_value *))))
    {
       free (value);
       return NULL;
    }

    ((json_builder_value *) value)->additional_length_allocated = length;

    return value;
}

json_value * json_array_push (json_value * array, json_value * value)
{
   assert (array->type == json_array);

   if (!builderize (array) || !builderize (value))
      return NULL;

   if (((json_builder_value *) array)->additional_length_allocated > 0)
   {
      -- ((json_builder_value *) array)->additional_length_allocated;
   }
   else
   {
      json_value ** values_new = (json_value **) realloc
            (array->u.array.values, sizeof (json_value *) * (array->u.array.length + 1));

      if (!values_new)
         return NULL;

      array->u.array.values = values_new;
   }

   array->u.array.values [array->u.array.length] = value;
   ++ array->u.array.length;

   value->parent = array;

   return value;
}

json_value * json_object_new (size_t length)
{
    json_value * value = (json_value *) calloc (1, sizeof (json_builder_value));

    if (!value)
       return NULL;

    ((json_builder_value *) value)->is_builder_value = 1;

    value->type = json_object;

    if (! (value->u.object.values = (json_object_entry *) calloc
           (length, sizeof (*value->u.object.values))))
    {
       free (value);
       return NULL;
    }

    ((json_builder_value *) value)->additional_length_allocated = length;

    return value;
}

json_value * json_object_push (json_value * object,
                               const json_char * name,
                               json_value * value)
{
   return json_object_push_length (object, strlen (name), name, value);
}

json_value * json_object_push_length (json_value * object,
                                      unsigned int name_length, const json_char * name,
                                      json_value * value)
{
   json_char * name_copy;

   assert (object->type == json_object);

   if (! (name_copy = (json_char *) malloc ((name_length + 1) * sizeof (json_char))))
      return NULL;
   
   memcpy (name_copy, name, name_length * sizeof (json_char));
   name_copy [name_length] = 0;

   if (!json_object_push_nocopy (object, name_length, name_copy, value))
   {
      free (name_copy);
      return NULL;
   }

   return value;
}

json_value * json_object_push_nocopy (json_value * object,
                                      unsigned int name_length, json_char * name,
                                      json_value * value)
{
   json_object_entry * entry;

   assert (object->type == json_object);

   if (!builderize (object) || !builderize (value))
      return NULL;

   if (((json_builder_value *) object)->additional_length_allocated > 0)
   {
      -- ((json_builder_value *) object)->additional_length_allocated;
   }
   else
   {
      json_object_entry * values_new = (json_object_entry *)
            realloc (object->u.object.values, sizeof (*object->u.object.values)
                            * (object->u.object.length + 1));

      if (!values_new)
         return NULL;

      object->u.object.values = values_new;
   }

   entry = object->u.object.values + object->u.object.length;

   entry->name_length = name_length;
   entry->name = name;
   entry->value = value;

   ++ object->u.object.length;

   value->parent = object;

   return value;
}

json_value * json_string_new (const json_char * buf)
{
   return json_string_new_length (strlen (buf), buf);
}

json_value * json_string_new_length (unsigned int length, const json_char * buf)
{
   json_value * value;
   json_char * copy = (json_char *) malloc ((length + 1) * sizeof (json_char));

   if (!copy)
      return NULL;
   
   memcpy (copy, buf, length * sizeof (json_char));
   copy [length] = 0;

   if (! (value = json_string_new_nocopy (length, copy)))
   {
      free (copy);
      return NULL;
   }

   return value;
}

json_value * json_string_new_nocopy (unsigned int length, json_char * buf)
{
   json_value * value = (json_value *) calloc (1, sizeof (json_builder_value));
   
   if (!value)
      return NULL;

   ((json_builder_value *) value)->is_builder_value = 1;

   value->type = json_string;
   value->u.string.length = length;
   value->u.string.ptr = buf;

   return value;
}

json_value * json_integer_new (json_int_t integer)
{
   json_value * value = (json_value *) calloc (1, sizeof (json_builder_value));
   
   if (!value)
      return NULL;

   ((json_builder_value *) value)->is_builder_value = 1;

   value->type = json_integer;
   value->u.integer = integer;

   return value;
}

json_value * json_double_new (double dbl)
{
   json_value * value = (json_value *) calloc (1, sizeof (json_builder_value));
   
   if (!value)
      return NULL;

   ((json_builder_value *) value)->is_builder_value = 1;

   value->type = json_double;
   value->u.dbl = dbl;

   return value;
}

json_value * json_boolean_new (int b)
{
   json_value * value = (json_value *) calloc (1, sizeof (json_builder_value));
   
   if (!value)
      return NULL;

   ((json_builder_value *) value)->is_builder_value = 1;

   value->type = json_boolean;
   value->u.boolean = b;

   return value;
}

json_value * json_null_new (void)
{
   json_value * value = (json_value *) calloc (1, sizeof (json_builder_value));
   
   if (!value)
      return NULL;

   ((json_builder_value *) value)->is_builder_value = 1;

   value->type = json_null;

   return value;
}

void json_object_sort (json_value * object, json_value * proto)
{
   unsigned int i, out_index = 0;

   if (!builderize (object))
      return;  /* TODO error */

   assert (object->type == json_object);
   assert (proto->type == json_object);

   for (i = 0; i < proto->u.object.length; ++ i)
   {
      unsigned int j;
      json_object_entry proto_entry = proto->u.object.values [i];

      for (j = 0; j < object->u.object.length; ++ j)
      {
         json_object_entry entry = object->u.object.values [j];

         if (entry.name_length != proto_entry.name_length)
            continue;

         if (memcmp (entry.name, proto_entry.name, entry.name_length) != 0)
            continue;

         object->u.object.values [j] = object->u.object.values [out_index];
         object->u.object.values [out_index] = entry;

         ++ out_index;
      }
   }
}

json_value * json_object_merge (json_value * objectA, json_value * objectB)
{
   unsigned int i;

   assert (objectA->type == json_object);
   assert (objectB->type == json_object);
   assert (objectA != objectB);

   if (!builderize (objectA) || !builderize (objectB))
      return NULL;

   if (objectB->u.object.length <=
        ((json_builder_value *) objectA)->additional_length_allocated)
   {
      ((json_builder_value *) objectA)->additional_length_allocated
          -= objectB->u.object.length;
   }
   else
   {
      json_object_entry * values_new;

      unsigned int alloc =
          objectA->u.object.length
              + ((json_builder_value *) objectA)->additional_length_allocated
              + objectB->u.object.length;

      if (! (values_new = (json_object_entry *)
            realloc (objectA->u.object.values, sizeof (json_object_entry) * alloc)))
      {
          return NULL;
      }

      objectA->u.object.values = values_new;
   }

   for (i = 0; i < objectB->u.object.length; ++ i)
   {
      json_object_entry * entry = &objectA->u.object.values[objectA->u.object.length + i];

      *entry = objectB->u.object.values[i];
      entry->value->parent = objectA;
   }

   objectA->u.object.length += objectB->u.object.length;

   free (objectB->u.object.values);
   free (objectB);

   return objectA;
}

static size_t measure_string (unsigned int length,
                              const json_char * str)
{
   unsigned int i;
   size_t measured_length = 0;

   for(i = 0; i < length; ++ i)
   {
      json_char c = str [i];

      switch (c)
      {
      case '"':
      case '\\':
      case '\b':
      case '\f':
      case '\n':
      case '\r':
      case '\t':

         measured_length += 2;
         break;

      default:

         ++ measured_length;
         break;
      };
   };

   return measured_length;
}

#define PRINT_ESCAPED(c) do {  \
   *buf ++ = '\\';             \
   *buf ++ = (c);              \
} while(0);                    \

static size_t serialize_string (json_char * buf,
                                unsigned int length,
                                const json_char * str)
{
   json_char * orig_buf = buf;
   unsigned int i;

   for(i = 0; i < length; ++ i)
   {
      json_char c = str [i];

      switch (c)
      {
      case '"':   PRINT_ESCAPED ('\"');  continue;
      case '\\':  PRINT_ESCAPED ('\\');  continue;
      case '\b':  PRINT_ESCAPED ('b');   continue;
      case '\f':  PRINT_ESCAPED ('f');   continue;
      case '\n':  PRINT_ESCAPED ('n');   continue;
      case '\r':  PRINT_ESCAPED ('r');   continue;
      case '\t':  PRINT_ESCAPED ('t');   continue;

      default:

         *buf ++ = c;
         break;
      };
   };

   return buf - orig_buf;
}

size_t json_measure (const json_value * value)
{
   return json_measure_ex (value, default_opts);
}

#define MEASURE_NEWLINE() do {                     \
   ++ newlines;                                    \
   indents += depth;                               \
} while(0);                                        \

size_t json_measure_ex (const json_value * value, json_serialize_opts opts)
{
   size_t total = 1;  /* null terminator */
   size_t newlines = 0;
   size_t depth = 0;
   size_t indents = 0;
   int flags;
   int bracket_size, comma_size, colon_size;

   flags = get_serialize_flags (opts);

   /* to reduce branching
    */
   bracket_size = flags & f_spaces_around_brackets ? 2 : 1;
   comma_size = flags & f_spaces_after_commas ? 2 : 1;
   colon_size = flags & f_spaces_after_colons ? 2 : 1;

   while (value)
   {
      json_int_t integer;
      json_object_entry * entry;

      switch (value->type)
      {
         case json_array:

            if (((json_builder_value *) value)->length_iterated == 0)
            {
               if (value->u.array.length == 0)
               {
                  total += 2;  /* `[]` */
                  break;
               }

               total += bracket_size;  /* `[` */

               ++ depth;
               MEASURE_NEWLINE(); /* \n after [ */
            }

            if (((json_builder_value *) value)->length_iterated == value->u.array.length)
            {
               -- depth;
               MEASURE_NEWLINE();
               total += bracket_size;  /* `]` */

               ((json_builder_value *) value)->length_iterated = 0;
               break;
            }

            if (((json_builder_value *) value)->length_iterated > 0)
            {
               total += comma_size;  /* `, ` */

               MEASURE_NEWLINE();
            }

            ((json_builder_value *) value)->length_iterated++;
            value = value->u.array.values [((json_builder_value *) value)->length_iterated - 1];
            continue;

         case json_object:

            if (((json_builder_value *) value)->length_iterated == 0)
            {
               if (value->u.object.length == 0)
               {
                  total += 2;  /* `{}` */
                  break;
               }

               total += bracket_size;  /* `{` */

               ++ depth;
               MEASURE_NEWLINE(); /* \n after { */
            }

            if (((json_builder_value *) value)->length_iterated == value->u.object.length)
            {
               -- depth;
               MEASURE_NEWLINE();
               total += bracket_size;  /* `}` */

               ((json_builder_value *) value)->length_iterated = 0;
               break;
            }

            if (((json_builder_value *) value)->length_iterated > 0)
            {
               total += comma_size;  /* `, ` */
               MEASURE_NEWLINE();
            }

            entry = value->u.object.values + (((json_builder_value *) value)->length_iterated ++);

            total += 2 + colon_size;  /* `"": ` */
            total += measure_string (entry->name_length, entry->name);

            value = entry->value;
            continue;

         case json_string:

            total += 2;  /* `""` */
            total += measure_string (value->u.string.length, value->u.string.ptr);
            break;

         case json_integer:

            integer = value->u.integer;

            if (integer < 0)
            {
               total += 1;  /* `-` */
               integer = - integer;
            }

            ++ total;  /* first digit */

            while (integer >= 10)
            {
               ++ total;  /* another digit */
               integer /= 10;
            }

            break;

         case json_double:

            total += snprintf (NULL, 0, "%g", value->u.dbl);

            /* Because sometimes we need to add ".0" if sprintf does not do it
             * for us. Downside is that we allocate more bytes than strictly
             * needed for serialization.
             */
            total += 2;

            break;

         case json_boolean:

            total += value->u.boolean ? 
               4:  /* `true` */
               5;  /* `false` */

            break;

         case json_null:

            total += 4;  /* `null` */
            break;

         default:
            break;
      };

      value = value->parent;
   }

   if (opts.mode == json_serialize_mode_multiline)
   {
      total += newlines * (((opts.opts & json_serialize_opt_CRLF) ? 2 : 1) + opts.indent_size);
      total += indents * opts.indent_size;
   }

   return total;
}

void json_serialize (json_char * buf, const json_value * value)
{
   json_serialize_ex (buf, value, default_opts);
}

#define PRINT_NEWLINE() do {                          \
   if (opts.mode == json_serialize_mode_multiline) {  \
      if (opts.opts & json_serialize_opt_CRLF)        \
         *buf ++ = '\r';                              \
      *buf ++ = '\n';                                 \
      for(i = 0; i < indent; ++ i)                    \
         *buf ++ = indent_char;                       \
   }                                                  \
} while(0);                                           \

#define PRINT_OPENING_BRACKET(c) do {                 \
   *buf ++ = (c);                                     \
   if (flags & f_spaces_around_brackets)              \
      *buf ++ = ' ';                                  \
} while(0);                                           \

#define PRINT_CLOSING_BRACKET(c) do {                 \
   if (flags & f_spaces_around_brackets)              \
      *buf ++ = ' ';                                  \
   *buf ++ = (c);                                     \
} while(0);                                           \

void json_serialize_ex (json_char * buf, const json_value * value, json_serialize_opts opts)
{
   json_int_t integer, orig_integer;
   json_object_entry * entry;
   json_char * ptr, * dot;
   int indent = 0;
   char indent_char;
   int i;
   int flags;

   flags = get_serialize_flags (opts);

   indent_char = flags & f_tabs ? '\t' : ' ';

   while (value)
   {
      switch (value->type)
      {
         case json_array:

            if (((json_builder_value *) value)->length_iterated == 0)
            {
               if (value->u.array.length == 0)
               {
                  *buf ++ = '[';
                  *buf ++ = ']';

                  break;
               }

               PRINT_OPENING_BRACKET ('[');

               indent += opts.indent_size;
               PRINT_NEWLINE();
            }

            if (((json_builder_value *) value)->length_iterated == value->u.array.length)
            {
               indent -= opts.indent_size;
               PRINT_NEWLINE();
               PRINT_CLOSING_BRACKET (']');

               ((json_builder_value *) value)->length_iterated = 0;
               break;
            }

            if (((json_builder_value *) value)->length_iterated > 0)
            {
               *buf ++ = ',';

               if (flags & f_spaces_after_commas)
                  *buf ++ = ' ';

               PRINT_NEWLINE();
            }

            ((json_builder_value *) value)->length_iterated++;
            value = value->u.array.values [((json_builder_value *) value)->length_iterated - 1];
            continue;

         case json_object:

            if (((json_builder_value *) value)->length_iterated == 0)
            {
               if (value->u.object.length == 0)
               {
                  *buf ++ = '{';
                  *buf ++ = '}';

                  break;
               }

               PRINT_OPENING_BRACKET ('{');

               indent += opts.indent_size;
               PRINT_NEWLINE();
            }

            if (((json_builder_value *) value)->length_iterated == value->u.object.length)
            {
               indent -= opts.indent_size;
               PRINT_NEWLINE();
               PRINT_CLOSING_BRACKET ('}');

               ((json_builder_value *) value)->length_iterated = 0;
               break;
            }

            if (((json_builder_value *) value)->length_iterated > 0)
            {
               *buf ++ = ',';

               if (flags & f_spaces_after_commas)
                  *buf ++ = ' ';

               PRINT_NEWLINE();
            }

            entry = value->u.object.values + (((json_builder_value *) value)->length_iterated ++);

            *buf ++ = '\"';
            buf += serialize_string (buf, entry->name_length, entry->name);
            *buf ++ = '\"';
            *buf ++ = ':';

            if (flags & f_spaces_after_colons)
               *buf ++ = ' ';

            value = entry->value;
            continue;

         case json_string:

            *buf ++ = '\"';
            buf += serialize_string (buf, value->u.string.length, value->u.string.ptr);
            *buf ++ = '\"';
            break;

         case json_integer:

            integer = value->u.integer;

            if (integer < 0)
            {
               *buf ++ = '-';
               integer = - integer;
            }

            orig_integer = integer;

            ++ buf;

            while (integer >= 10)
            {
               ++ buf;
               integer /= 10;
            }

            integer = orig_integer;
            ptr = buf;

            do
            {
               *-- ptr = "0123456789"[integer % 10];

            } while ((integer /= 10) > 0);

            break;

         case json_double:

            ptr = buf;

            buf += sprintf (buf, "%g", value->u.dbl);

            if ((dot = strchr (ptr, ',')))
            {
               *dot = '.';
            }
            else if (!strchr (ptr, '.') && !strchr (ptr, 'e'))
            {
               *buf ++ = '.';
               *buf ++ = '0';
            }

            break;

         case json_boolean:

            if (value->u.boolean)
            {
               memcpy (buf, "true", 4);
               buf += 4;
            }
            else
            {
               memcpy (buf, "false", 5);
               buf += 5;
            }

            break;

         case json_null:

            memcpy (buf, "null", 4);
            buf += 4;
            break;

         default:
            break;
      };

      value = value->parent;
   }

   *buf = 0;
}

void json_builder_free (json_value * value)
{
   json_value * cur_value;

   if (!value)
      return;

   value->parent = 0;

   while (value)
   {
      switch (value->type)
      {
         case json_array:

            if (!value->u.array.length)
            {
               free (value->u.array.values);
               break;
            }

            value = value->u.array.values [-- value->u.array.length];
            continue;

         case json_object:

            if (!value->u.object.length)
            {
               free (value->u.object.values);
               break;
            }

            -- value->u.object.length;

            if (((json_builder_value *) value)->is_builder_value)
            {
               /* Names are allocated separately for builder values.  In parser
                * values, they are part of the same allocation as the values array
                * itself.
                */
               free (value->u.object.values [value->u.object.length].name);
            }

            value = value->u.object.values [value->u.object.length].value;
            continue;

         case json_string:

            free (value->u.string.ptr);
            break;

         default:
            break;
      };

      cur_value = value;
      value = value->parent;
      free (cur_value);
   }
}







/* Upstream source: json-parser/json.c */
#line 1 "json-parser/json.c"
/* vim: set et ts=3 sw=3 sts=3 ft=c:
 *
 * Copyright (C) 2012-2021 the json-parser authors  All rights reserved.
 * https://github.com/json-parser/json-parser
 *
 * Redistribution and use in source and binary forms, with or without
 * modification, are permitted provided that the following conditions
 * are met:
 *
 * 1. Redistributions of source code must retain the above copyright
 *   notice, this list of conditions and the following disclaimer.
 *
 * 2. Redistributions in binary form must reproduce the above copyright
 *   notice, this list of conditions and the following disclaimer in the
 *   documentation and/or other materials provided with the distribution.
 *
 * THIS SOFTWARE IS PROVIDED BY THE AUTHOR AND CONTRIBUTORS ``AS IS'' AND
 * ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
 * IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
 * ARE DISCLAIMED.  IN NO EVENT SHALL THE AUTHOR OR CONTRIBUTORS BE LIABLE
 * FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
 * DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS
 * OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION)
 * HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT
 * LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY
 * OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF
 * SUCH DAMAGE.
 */

/* Already included: json-parser/json.h */

#line 30 "json-parser/json.c"


#ifdef _MSC_VER
   #ifndef _CRT_SECURE_NO_WARNINGS
      #define _CRT_SECURE_NO_WARNINGS
   #endif
#endif

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <limits.h>
#include <math.h>

#if defined(__STDC_VERSION__) && __STDC_VERSION__ >= 199901L
   /* C99 might give us uintptr_t and UINTPTR_MAX but they also might not be provided */
   #include <stdint.h>
#endif

#ifndef JSON_INT_T_OVERRIDDEN
   #if defined(_MSC_VER)
      /* https://docs.microsoft.com/en-us/cpp/cpp/data-type-ranges */
      #define JSON_INT_MAX 9223372036854775807LL
   #elif defined(__STDC_VERSION__) && __STDC_VERSION__ >= 199901L
      /* C99 */
      #define JSON_INT_MAX INT_FAST64_MAX
   #else
      /* C89 */
      #include <limits.h>
      #define JSON_INT_MAX LONG_MAX
   #endif
#endif

#ifndef JSON_INT_MAX
#define JSON_INT_MAX (json_int_t)(((unsigned json_int_t)(-1)) / (unsigned json_int_t)2);
#endif

typedef unsigned int json_uchar;

const struct _json_value json_value_none;

static unsigned char hex_value (json_char c)
{
   if (isdigit((unsigned char)c))
      return c - '0';

   switch (c) {
      case 'a': case 'A': return 0x0A;
      case 'b': case 'B': return 0x0B;
      case 'c': case 'C': return 0x0C;
      case 'd': case 'D': return 0x0D;
      case 'e': case 'E': return 0x0E;
      case 'f': case 'F': return 0x0F;
      default: return 0xFF;
   }
}

static int would_overflow (json_int_t value, json_char b)
{
   return ((JSON_INT_MAX - (b - '0')) / 10 ) < value;
}

typedef struct
{
   size_t used_memory;

   json_settings settings;
   int first_pass;

   const json_char * ptr;
   unsigned int cur_line, cur_col;

} json_state;

static void * default_alloc (size_t size, int zero, void * user_data)
{
   (void)user_data; /* ignore unused-parameter warn */
   return zero ? calloc (1, size) : malloc (size);
}

static void default_free (void * ptr, void * user_data)
{
   (void)user_data; /* ignore unused-parameter warn */
   free (ptr);
}

static void * json_alloc (json_state * state, size_t size, int zero)
{
   if ((ULONG_MAX - 8 - state->used_memory) < size)
      return 0;

   if (state->settings.max_memory
         && (state->used_memory += size) > state->settings.max_memory)
   {
      return 0;
   }

   return state->settings.mem_alloc (size, zero, state->settings.user_data);
}

static int new_value (json_state * state,
                      json_value ** top, json_value ** root, json_value ** alloc,
                      json_type type)
{
   json_value * value;
   size_t values_size;

   if (!state->first_pass)
   {
      value = *top = *alloc;
      *alloc = (*alloc)->_reserved.next_alloc;

      if (!*root)
         *root = value;

      switch (value->type)
      {
         case json_array:

            if (value->u.array.length == 0)
               break;

            if (! (value->u.array.values = (json_value **) json_alloc
               (state, value->u.array.length * sizeof (json_value *), 0)) )
            {
               return 0;
            }

            value->u.array.length = 0;
            break;

         case json_object:

            if (value->u.object.length == 0)
               break;

            values_size = sizeof (*value->u.object.values) * value->u.object.length;

            if (! (value->u.object.values = (json_object_entry *) json_alloc
               #ifdef UINTPTR_MAX
                  (state, values_size + ((uintptr_t) value->u.object.values), 0)) )
               #else
                  (state, values_size + ((size_t) value->u.object.values), 0)) )
               #endif
            {
               return 0;
            }

            value->_reserved.object_mem = (void *) (((char *) value->u.object.values) + values_size);

            value->u.object.length = 0;
            break;

         case json_string:

            if (! (value->u.string.ptr = (json_char *) json_alloc
               (state, (value->u.string.length + 1) * sizeof (json_char), 0)) )
            {
               return 0;
            }

            value->u.string.length = 0;
            break;

         default:
            break;
      };

      return 1;
   }

   if (! (value = (json_value *) json_alloc
         (state, sizeof (json_value) + state->settings.value_extra, 1)))
   {
      return 0;
   }

   if (!*root)
      *root = value;

   value->type = type;
   value->parent = *top;

   #ifdef JSON_TRACK_SOURCE
      value->line = state->cur_line;
      value->col = state->cur_col;
   #endif

   if (*alloc)
      (*alloc)->_reserved.next_alloc = value;

   *alloc = *top = value;

   return 1;
}

#define whitespace \
   case '\n': ++ state.cur_line;  state.cur_col = 0; /* FALLTHRU */ \
   case ' ': /* FALLTHRU */ case '\t': /* FALLTHRU */ case '\r'

#define string_add(b)  \
   do { if (!state.first_pass) string [string_length] = b;  ++ string_length; } while (0);

#define line_and_col \
   state.cur_line, state.cur_col

static const long
   flag_next             = 1 << 0,
   flag_reproc           = 1 << 1,
   flag_need_comma       = 1 << 2,
   flag_seek_value       = 1 << 3,
   flag_escaped          = 1 << 4,
   flag_string           = 1 << 5,
   flag_need_colon       = 1 << 6,
   flag_done             = 1 << 7,
   flag_num_negative     = 1 << 8,
   flag_num_zero         = 1 << 9,
   flag_num_e            = 1 << 10,
   flag_num_e_got_sign   = 1 << 11,
   flag_num_e_negative   = 1 << 12,
   flag_line_comment     = 1 << 13,
   flag_block_comment    = 1 << 14,
   flag_num_got_decimal  = 1 << 15;

json_value * json_parse_ex (json_settings * settings,
                            const json_char * json,
                            size_t length,
                            char * error_buf)
{
   char error [json_error_max];
   const json_char * end;
   json_value * top, * root, * alloc = 0;
   json_state state = { 0 };
   long flags = 0;
   int num_digits = 0;
   double num_e = 0, num_fraction = 0;

   /* Skip UTF-8 BOM
    */
   if (length >= 3 && ((unsigned char) json [0]) == 0xEF
                   && ((unsigned char) json [1]) == 0xBB
                   && ((unsigned char) json [2]) == 0xBF)
   {
      json += 3;
      length -= 3;
   }

   error[0] = '\0';
   end = (json + length);

   memcpy (&state.settings, settings, sizeof (json_settings));

   if (!state.settings.mem_alloc)
      state.settings.mem_alloc = default_alloc;

   if (!state.settings.mem_free)
      state.settings.mem_free = default_free;

   for (state.first_pass = 1; state.first_pass >= 0; -- state.first_pass)
   {
      json_uchar uchar;
      unsigned char uc_b1, uc_b2, uc_b3, uc_b4;
      json_char * string = 0;
      unsigned int string_length = 0;

      top = root = 0;
      flags = flag_seek_value;

      state.cur_line = 1;

      for (state.ptr = json ;; ++ state.ptr)
      {
         json_char b = (state.ptr == end ? 0 : *state.ptr);

         if (flags & flag_string)
         {
            if (!b)
            {  sprintf (error, "%u:%u: Unexpected EOF in string", line_and_col);
               goto e_failed;
            }

            if (string_length > UINT_MAX - 8)
               goto e_overflow;

            if (flags & flag_escaped)
            {
               flags &= ~ flag_escaped;

               switch (b)
               {
                  case 'b':  string_add ('\b');  break;
                  case 'f':  string_add ('\f');  break;
                  case 'n':  string_add ('\n');  break;
                  case 'r':  string_add ('\r');  break;
                  case 't':  string_add ('\t');  break;
                  case 'u':

                    if (end - state.ptr <= 4 ||
                        (uc_b1 = hex_value (*++ state.ptr)) == 0xFF ||
                        (uc_b2 = hex_value (*++ state.ptr)) == 0xFF ||
                        (uc_b3 = hex_value (*++ state.ptr)) == 0xFF ||
                        (uc_b4 = hex_value (*++ state.ptr)) == 0xFF)
                    {
                        sprintf (error, "%u:%u: Invalid character value `%c`", line_and_col, b);
                        goto e_failed;
                    }

                    uc_b1 = (uc_b1 << 4) | uc_b2;
                    uc_b2 = (uc_b3 << 4) | uc_b4;
                    uchar = (uc_b1 << 8) | uc_b2;

                    if ((uchar & 0xF800) == 0xD800) {
                        json_uchar uchar2;

                        if (end - state.ptr <= 6 || (*++ state.ptr) != '\\' || (*++ state.ptr) != 'u' ||
                            (uc_b1 = hex_value (*++ state.ptr)) == 0xFF ||
                            (uc_b2 = hex_value (*++ state.ptr)) == 0xFF ||
                            (uc_b3 = hex_value (*++ state.ptr)) == 0xFF ||
                            (uc_b4 = hex_value (*++ state.ptr)) == 0xFF)
                        {
                            sprintf (error, "%u:%u: Invalid character value `%c`", line_and_col, b);
                            goto e_failed;
                        }

                        uc_b1 = (uc_b1 << 4) | uc_b2;
                        uc_b2 = (uc_b3 << 4) | uc_b4;
                        uchar2 = (uc_b1 << 8) | uc_b2;

                        uchar = 0x010000 | ((uchar & 0x3FF) << 10) | (uchar2 & 0x3FF);
                    }

                    if (sizeof (json_char) >= sizeof (json_uchar) || (uchar <= 0x7F))
                    {
                       string_add ((json_char) uchar);
                       break;
                    }

                    if (uchar <= 0x7FF)
                    {
                        if (state.first_pass)
                           string_length += 2;
                        else
                        {  string [string_length ++] = 0xC0 | (uchar >> 6);
                           string [string_length ++] = 0x80 | (uchar & 0x3F);
                        }

                        break;
                    }

                    if (uchar <= 0xFFFF) {
                        if (state.first_pass)
                           string_length += 3;
                        else
                        {  string [string_length ++] = 0xE0 | (uchar >> 12);
                           string [string_length ++] = 0x80 | ((uchar >> 6) & 0x3F);
                           string [string_length ++] = 0x80 | (uchar & 0x3F);
                        }

                        break;
                    }

                    if (state.first_pass)
                       string_length += 4;
                    else
                    {  string [string_length ++] = 0xF0 | (uchar >> 18);
                       string [string_length ++] = 0x80 | ((uchar >> 12) & 0x3F);
                       string [string_length ++] = 0x80 | ((uchar >> 6) & 0x3F);
                       string [string_length ++] = 0x80 | (uchar & 0x3F);
                    }

                    break;

                  default:
                     string_add (b);
               };

               continue;
            }

            if (b == '\\')
            {
               flags |= flag_escaped;
               continue;
            }

            if (b == '"')
            {
               if (!state.first_pass)
                  string [string_length] = 0;

               flags &= ~ flag_string;
               string = 0;

               switch (top->type)
               {
                  case json_string:

                     top->u.string.length = string_length;
                     flags |= flag_next;

                     break;

                  case json_object:

                     if (state.first_pass) {
                        json_char **chars = (json_char **) &top->u.object.values;
                        chars[0] += string_length + 1;
                     }
                     else
                     {
                        top->u.object.values [top->u.object.length].name
                           = (json_char *) top->_reserved.object_mem;

                        top->u.object.values [top->u.object.length].name_length
                           = string_length;

                        (*(json_char **) &top->_reserved.object_mem) += string_length + 1;
                     }

                     flags |= flag_seek_value | flag_need_colon;
                     continue;

                  default:
                     break;
               };
            }
            else
            {
               string_add (b);
               continue;
            }
         }

         if (state.settings.settings & json_enable_comments)
         {
            if (flags & (flag_line_comment | flag_block_comment))
            {
               if (flags & flag_line_comment)
               {
                  if (b == '\r' || b == '\n' || !b)
                  {
                     flags &= ~ flag_line_comment;
                     -- state.ptr;  /* so null can be reproc'd */
                  }

                  continue;
               }

               if (flags & flag_block_comment)
               {
                  if (!b)
                  {  sprintf (error, "%u:%u: Unexpected EOF in block comment", line_and_col);
                     goto e_failed;
                  }

                  if (b == '*' && state.ptr < (end - 1) && state.ptr [1] == '/')
                  {
                     flags &= ~ flag_block_comment;
                     ++ state.ptr;  /* skip closing sequence */
                  }

                  continue;
               }
            }
            else if (b == '/')
            {
               if (! (flags & (flag_seek_value | flag_done)) && top->type != json_object)
               {  sprintf (error, "%u:%u: Comment not allowed here", line_and_col);
                  goto e_failed;
               }

               if (++ state.ptr == end)
               {  sprintf (error, "%u:%u: EOF unexpected", line_and_col);
                  goto e_failed;
               }

               switch (b = *state.ptr)
               {
                  case '/':
                     flags |= flag_line_comment;
                     continue;

                  case '*':
                     flags |= flag_block_comment;
                     continue;

                  default:
                     sprintf (error, "%u:%u: Unexpected `%c` in comment opening sequence", line_and_col, b);
                     goto e_failed;
               };
            }
         }

         if (flags & flag_done)
         {
            if (!b)
               break;

            switch (b)
            {
               whitespace:
                  continue;

               default:

                  sprintf (error, "%u:%u: Trailing garbage: `%c`",
                           line_and_col, b);

                  goto e_failed;
            };
         }

         if (flags & flag_seek_value)
         {
            switch (b)
            {
               whitespace:
                  continue;

               case ']':

                  if (top && top->type == json_array)
                     flags = (flags & ~ (flag_need_comma | flag_seek_value)) | flag_next;
                  else
                  {  sprintf (error, "%u:%u: Unexpected `]`", line_and_col);
                     goto e_failed;
                  }

                  break;

               default:

                  if (flags & flag_need_comma)
                  {
                     if (b == ',')
                     {  flags &= ~ flag_need_comma;
                        continue;
                     }
                     else
                     {
                        sprintf (error, "%u:%u: Expected `,` before `%c`",
                                 line_and_col, b);

                        goto e_failed;
                     }
                  }

                  if (flags & flag_need_colon)
                  {
                     if (b == ':')
                     {  flags &= ~ flag_need_colon;
                        continue;
                     }
                     else
                     {
                        sprintf (error, "%u:%u: Expected `:` before `%c`",
                                 line_and_col, b);

                        goto e_failed;
                     }
                  }

                  flags &= ~ flag_seek_value;

                  switch (b)
                  {
                     case '{':

                        if (!new_value (&state, &top, &root, &alloc, json_object))
                           goto e_alloc_failure;

                        continue;

                     case '[':

                        if (!new_value (&state, &top, &root, &alloc, json_array))
                           goto e_alloc_failure;

                        flags |= flag_seek_value;
                        continue;

                     case '"':

                        if (!new_value (&state, &top, &root, &alloc, json_string))
                           goto e_alloc_failure;

                        flags |= flag_string;

                        string = top->u.string.ptr;
                        string_length = 0;

                        continue;

                     case 't':

                        if ((end - state.ptr) <= 3 || *(++ state.ptr) != 'r' ||
                            *(++ state.ptr) != 'u' || *(++ state.ptr) != 'e')
                        {
                           goto e_unknown_value;
                        }

                        if (!new_value (&state, &top, &root, &alloc, json_boolean))
                           goto e_alloc_failure;

                        top->u.boolean = 1;

                        flags |= flag_next;
                        break;

                     case 'f':

                        if ((end - state.ptr) <= 4 || *(++ state.ptr) != 'a' ||
                            *(++ state.ptr) != 'l' || *(++ state.ptr) != 's' ||
                            *(++ state.ptr) != 'e')
                        {
                           goto e_unknown_value;
                        }

                        if (!new_value (&state, &top, &root, &alloc, json_boolean))
                           goto e_alloc_failure;

                        flags |= flag_next;
                        break;

                     case 'n':

                        if ((end - state.ptr) <= 3 || *(++ state.ptr) != 'u' ||
                            *(++ state.ptr) != 'l' || *(++ state.ptr) != 'l')
                        {
                           goto e_unknown_value;
                        }

                        if (!new_value (&state, &top, &root, &alloc, json_null))
                           goto e_alloc_failure;

                        flags |= flag_next;
                        break;

                     default:

                        if (isdigit ((unsigned char) b) || b == '-')
                        {
                           if (!new_value (&state, &top, &root, &alloc, json_integer))
                              goto e_alloc_failure;

                           if (!state.first_pass)
                           {
                              while (isdigit ((unsigned char) b) || b == '+' || b == '-'
                                        || b == 'e' || b == 'E' || b == '.')
                              {
                                 if ( (++ state.ptr) == end)
                                 {
                                    b = 0;
                                    break;
                                 }

                                 b = *state.ptr;
                              }

                              flags |= flag_next | flag_reproc;
                              break;
                           }

                           flags &= ~ (flag_num_negative | flag_num_e |
                                        flag_num_e_got_sign | flag_num_e_negative |
                                           flag_num_zero);

                           num_digits = 0;
                           num_fraction = 0;
                           num_e = 0;

                           if (b != '-')
                           {
                              flags |= flag_reproc;
                              break;
                           }

                           flags |= flag_num_negative;
                           continue;
                        }
                        else
                        {  sprintf (error, "%u:%u: Unexpected `%c` when seeking value", line_and_col, b);
                           goto e_failed;
                        }
                  };
            };
         }
         else
         {
            switch (top->type)
            {
            case json_object:

               switch (b)
               {
                  whitespace:
                     continue;

                  case '"':

                     if (flags & flag_need_comma)
                     {  sprintf (error, "%u:%u: Expected `,` before `\"`", line_and_col);
                        goto e_failed;
                     }

                     flags |= flag_string;

                     string = (json_char *) top->_reserved.object_mem;
                     string_length = 0;

                     break;

                  case '}':

                     flags = (flags & ~ flag_need_comma) | flag_next;
                     break;

                  case ',':

                     if (flags & flag_need_comma)
                     {
                        flags &= ~ flag_need_comma;
                        break;
                     } /* FALLTHRU */

                  default:
                     sprintf (error, "%u:%u: Unexpected `%c` in object", line_and_col, b);
                     goto e_failed;
               };

               break;

            case json_integer:
            case json_double:

               if (isdigit ((unsigned char)b))
               {
                  ++ num_digits;

                  if (top->type == json_integer || flags & flag_num_e)
                  {
                     if (! (flags & flag_num_e))
                     {
                        if (flags & flag_num_zero)
                        {  sprintf (error, "%u:%u: Unexpected `0` before `%c`", line_and_col, b);
                           goto e_failed;
                        }

                        if (num_digits == 1 && b == '0')
                           flags |= flag_num_zero;
                     }
                     else
                     {
                        flags |= flag_num_e_got_sign;
                        num_e = (num_e * 10) + (b - '0');
                        continue;
                     }

                     if (would_overflow(top->u.integer, b))
                     {
                        json_int_t integer = top->u.integer;
                        -- num_digits;
                        -- state.ptr;
                        top->type = json_double;
                        top->u.dbl = (double)integer;
                        continue;
                     }

                     top->u.integer = (top->u.integer * 10) + (b - '0');
                     continue;
                  }

                  if (flags & flag_num_got_decimal)
                     num_fraction = (num_fraction * 10) + (b - '0');
                  else
                     top->u.dbl = (top->u.dbl * 10) + (b - '0');

                  continue;
               }

               if (b == '+' || b == '-')
               {
                  if ( (flags & flag_num_e) && !(flags & flag_num_e_got_sign))
                  {
                     flags |= flag_num_e_got_sign;

                     if (b == '-')
                        flags |= flag_num_e_negative;

                     continue;
                  }
               }
               else if (b == '.' && top->type == json_integer)
               {
                  json_int_t integer = top->u.integer;

                  if (!num_digits)
                  {  sprintf (error, "%u:%u: Expected digit before `.`", line_and_col);
                     goto e_failed;
                  }

                  top->type = json_double;
                  top->u.dbl = (double) integer;

                  flags |= flag_num_got_decimal;
                  num_digits = 0;
                  continue;
               }

               if (! (flags & flag_num_e))
               {
                  if (top->type == json_double)
                  {
                     if (!num_digits)
                     {  sprintf (error, "%u:%u: Expected digit after `.`", line_and_col);
                        goto e_failed;
                     }

                     top->u.dbl += num_fraction / pow (10.0, num_digits);
                  }

                  if (b == 'e' || b == 'E')
                  {
                     flags |= flag_num_e;

                     if (top->type == json_integer)
                     {
                        json_int_t integer = top->u.integer;
                        top->type = json_double;
                        top->u.dbl = (double) integer;
                     }

                     num_digits = 0;
                     flags &= ~ flag_num_zero;

                     continue;
                  }
               }
               else
               {
                  if (!num_digits)
                  {  sprintf (error, "%u:%u: Expected digit after `e`", line_and_col);
                     goto e_failed;
                  }

                  top->u.dbl *= pow (10.0, (flags & flag_num_e_negative ? - num_e : num_e));
               }

               if (flags & flag_num_negative)
               {
                  if (top->type == json_integer)
                     top->u.integer = - top->u.integer;
                  else
                     top->u.dbl = - top->u.dbl;
               }

               flags |= flag_next | flag_reproc;
               break;

            default:
               break;
            };
         }

         if (flags & flag_reproc)
         {
            flags &= ~ flag_reproc;
            -- state.ptr;
         }

         if (flags & flag_next)
         {
            flags = (flags & ~ flag_next) | flag_need_comma;

            if (!top->parent)
            {
               /* root value done */

               flags |= flag_done;
               continue;
            }

            if (top->parent->type == json_array)
               flags |= flag_seek_value;

            if (!state.first_pass)
            {
               json_value * parent = top->parent;

               switch (parent->type)
               {
                  case json_object:

                     parent->u.object.values
                        [parent->u.object.length].value = top;

                     break;

                  case json_array:

                     parent->u.array.values
                           [parent->u.array.length] = top;

                     break;

                  default:
                     break;
               };
            }

            if ( (++ top->parent->u.array.length) > UINT_MAX - 8)
               goto e_overflow;

            top = top->parent;

            continue;
         }
      }

      alloc = root;
   }

   return root;

e_unknown_value:

   sprintf (error, "%u:%u: Unknown value", line_and_col);
   goto e_failed;

e_alloc_failure:

   strcpy (error, "Memory allocation failure");
   goto e_failed;

e_overflow:

   sprintf (error, "%u:%u: Too long (caught overflow)", line_and_col);
   goto e_failed;

e_failed:

   if (error_buf)
   {
      if (*error)
         strcpy (error_buf, error);
      else
         strcpy (error_buf, "Unknown error");
   }

   if (state.first_pass)
      alloc = root;

   while (alloc)
   {
      top = alloc->_reserved.next_alloc;
      state.settings.mem_free (alloc, state.settings.user_data);
      alloc = top;
   }

   if (!state.first_pass)
      json_value_free_ex (&state.settings, root);

   return 0;
}

json_value * json_parse (const json_char * json, size_t length)
{
   json_settings settings = { 0 };
   return json_parse_ex (&settings, json, length, 0);
}

void json_value_free_ex (json_settings * settings, json_value * value)
{
   json_value * cur_value;

   if (!value)
      return;

   value->parent = 0;

   while (value)
   {
      switch (value->type)
      {
         case json_array:

            if (!value->u.array.length)
            {
               settings->mem_free (value->u.array.values, settings->user_data);
               break;
            }

            value = value->u.array.values [-- value->u.array.length];
            continue;

         case json_object:

            if (!value->u.object.length)
            {
               settings->mem_free (value->u.object.values, settings->user_data);
               break;
            }

            value = value->u.object.values [-- value->u.object.length].value;
            continue;

         case json_string:

            settings->mem_free (value->u.string.ptr, settings->user_data);
            break;

         default:
            break;
      };

      cur_value = value;
      value = value->parent;
      settings->mem_free (cur_value, settings->user_data);
   }
}

void json_value_free (json_value * value)
{
   json_settings settings = { 0 };
   settings.mem_free = default_free;
   json_value_free_ex (&settings, value);
}

/* Upstream source: src/SDTAnalysis.c */
#line 1 "src/SDTAnalysis.c"

/* Upstream source: src/SDTAnalysis.h */
#line 1 "src/SDTAnalysis.h"

/* Upstream source: src/SDTCommonMacros.h */
#line 1 "src/SDTCommonMacros.h"
#ifndef SDT_COMMONMACROS_H
#define SDT_COMMONMACROS_H

/** @file SDTCommonMacros.h
@defgroup commonmacros SDTCommonMacros.h: Macros
Macros for automatic generation of common functions
To use this macros you should define
 - The macro SDT_<TYPE> as the SDT type, without the leading "SDT". E.g. if the
type is SDTExample, then \code{.c}#define SDT_EXAMPLE Example \endcode
 - The macro SDT_<TYPE>_NEW_ARGS as the arguments to pass on to the initializer
function when instantiating during deserialization. E.g. \code{.c}#define
SDT_EXAMPLE_NEW_ARGS 1024, 8 // -> Calls SDTExample_new(1024, 8) \endcode
 - The macro SDT_<TYPE>_ATTRIBUTES(T, A) to be the list of attributes. An
attribute is defined inside the macro as "A(T, field, type, Field, key,
json_type, default)", where
   - "field" is the field name of the attribute in the struct
   - "type" is the C type of the attribute in the struct
   - "Field" is the field name of the attribute as in the setter and getter
functions (e.g. if the setter is "SDTType_setField", the "Field" is the field
name)
   - "key" is the key name of the attribute as in the json file
   - "json_type" is the json type of the attribute as in json_parser (without
the leading "json_")
   - "default" is the default value for the attribute
   .
   E.g. \code{.c}#define SDT_EXAMPLE_ATTRIBUTES(T, A)\
A(T, x, long, AttributeX, attribute_x, integer, 0)\
A(T, p, double, Pi, pi, double, 3.14)\endcode Here it has been declared that
  - `SDTExample` has a field `x` of type `long`
   - the the getter function is: `long SDTExample_getAttributeX(SDTExample *x)`
   - the the setter function is: `void SDTExample_setAttributeX(SDTExample *x,
long f)`
   - the corresponding key in a JSON object is `attribute_x`
   - the corresponding value in a JSON object is a `json_integer`
   - the default value is: `0`
   .
  - `SDTExample` has a field `p` of type `double`
   - the the getter function is: `double SDTExample_getPi(SDTExample *x)`
   - the the setter function is: `void SDTExample_setPi(SDTExample *x, double
f)`
   - the corresponding key in a JSON object is `pi`
   - the corresponding value in a JSON object is a `json_double`
   - the default value is: `3.14`
   .
 @{
*/

#ifndef __CONCAT
#define __CONCAT(X, Y) X##Y
#endif
#define _CONCAT(X, Y) __CONCAT(X, Y)
#define CONCAT(X, Y) _CONCAT(X, Y)

#define _STRINGIFY(X) #X
#define STRINGIFY(X) _STRINGIFY(X)

#define SDT_TYPE_FULL(SDT_TYPE) CONCAT(SDT, SDT_TYPE)

#define SDT_TYPE_COPY_H(SDT_TYPE)                                          \
  extern SDT_TYPE_FULL(SDT_TYPE) * CONCAT(SDT_TYPE_FULL(SDT_TYPE), _copy)( \
                                       SDT_TYPE_FULL(SDT_TYPE) * dest,     \
                                       const SDT_TYPE_FULL(SDT_TYPE) * src);
#define SDT_TYPE_COPY_A(SDT_TYPE, F, T, G, K, J, D) \
  CONCAT(SDT_TYPE_FULL(SDT_TYPE), CONCAT(_set, G))  \
  (dest, CONCAT(SDT_TYPE_FULL(SDT_TYPE), CONCAT(_get, G))(src));
#define SDT_TYPE_COPY(SDT_TYPE)                                        \
  SDT_TYPE_FULL(SDT_TYPE) * CONCAT(SDT_TYPE_FULL(SDT_TYPE), _copy)(    \
                                SDT_TYPE_FULL(SDT_TYPE) * dest,        \
                                const SDT_TYPE_FULL(SDT_TYPE) * src) { \
    SDT_TYPE##_ATTRIBUTES(SDT_TYPE, SDT_TYPE_COPY_A) return dest;      \
  }

/** @defgroup setget_macros Setters/Getters
Macros for generating setter and getter functions
@{ */

#define SDT_TYPE_GETTER_H(SDT_TYPE, F, T, G, K, J, D) \
  extern T CONCAT(SDT_TYPE_FULL(SDT_TYPE),            \
                  CONCAT(_get, G))(const SDT_TYPE_FULL(SDT_TYPE) * x);
#define SDT_TYPE_GETTER(SDT_TYPE, F, T, G, K, J, D)              \
  T CONCAT(SDT_TYPE_FULL(SDT_TYPE),                              \
           CONCAT(_get, G))(const SDT_TYPE_FULL(SDT_TYPE) * x) { \
    return x->F;                                                 \
  }
#define SDT_TYPE_SETTER_H(SDT_TYPE, F, T, S, K, J, D)           \
  extern void CONCAT(SDT_TYPE_FULL(SDT_TYPE), CONCAT(_set, S))( \
      const SDT_TYPE_FULL(SDT_TYPE) * x, T f);
#define SDT_TYPE_SETTER(SDT_TYPE, F, T, S, K, J, D)      \
  void CONCAT(SDT_TYPE_FULL(SDT_TYPE), CONCAT(_set, S))( \
      const SDT_TYPE_FULL(SDT_TYPE) * x, T f) {          \
    x->F = f;                                            \
  }

/** @brief Create getter function declarations for all attributes \par
See the example at the beginning of the section for an explanation of the
generated functions
@param[in] SDT_TYPE The SDT type macro */
#define SDT_TYPE_MAKE_GETTERS_H(SDT_TYPE) \
  SDT_TYPE##_ATTRIBUTES(SDT_TYPE, SDT_TYPE_GETTER_H)

/** @brief Create getter functions for all attributes \par
See the example at the beginning of the section for an explanation of the
generated functions
@param[in] SDT_TYPE The SDT type macro */
#define SDT_TYPE_MAKE_GETTERS(SDT_TYPE) \
  SDT_TYPE##_ATTRIBUTES(SDT_TYPE, SDT_TYPE_GETTER)

/** @brief Create setter function declarations for all attributes \par
See the example at the beginning of the section for an explanation of the
generated functions
@param[in] SDT_TYPE The SDT type macro */
#define SDT_TYPE_MAKE_SETTERS_H(SDT_TYPE) \
  SDT_TYPE##_ATTRIBUTES(SDT_TYPE, SDT_TYPE_SETTER_H)

/** @brief Create setter functions for all attributes \par
See the example at the beginning of the section for an explanation of the
generated functions
@param[in] SDT_TYPE The SDT type macro */
#define SDT_TYPE_MAKE_SETTERS(SDT_TYPE) \
  SDT_TYPE##_ATTRIBUTES(SDT_TYPE, SDT_TYPE_SETTER)

/** @} */

/** @defgroup json_macros JSON
Macros for generating JSON serialization and deserialization functions
@{ */

#define JSON_integer_FIELD integer
#define JSON_double_FIELD dbl
#define JSON_TYPE_FIELD(T) JSON_##T##_FIELD

#define SDT_JSON_PUSH(SDT_TYPE, F, T, G, K, J, D) \
  json_object_push(                               \
      obj, #K,                                    \
      json_##J##_new(CONCAT(SDT_TYPE_FULL(SDT_TYPE), CONCAT(_get, G))(x)));
#define SDT_JSON_PULL(SDT_TYPE, F, T, S, K, J, D)             \
  const json_value *v_##F = SDTJSON_object_get_by_key(x, #K); \
  CONCAT(SDT_TYPE_FULL(SDT_TYPE), CONCAT(_set, S))            \
  (y, (v_##F && (v_##F->type == json_##J)) ? v_##F->u.JSON_TYPE_FIELD(J) : D);
#define SDT_TYPE_INIT(SDT_TYPE, ...) \
  SDT_TYPE_FULL(SDT_TYPE) *y =       \
      CONCAT(SDT_TYPE_FULL(SDT_TYPE), _new)(__VA_ARGS__)

/** @brief Create the serialization function declaration
@param[in] SDT_TYPE The SDT type macro */
#define SDT_JSON_SERIALIZE_H(SDT_TYPE)               \
  extern json_value *CONCAT(SDT_TYPE_FULL(SDT_TYPE), \
                            _toJSON)(const SDT_TYPE_FULL(SDT_TYPE) * x);

/** @brief Create the serialization function \par
Following the example, the function would have the signature \code{.c}json_value
*SDTExample_toJSON(const SDTExample *x);\endcode The newly created `json_value`
instance will have to be manually deallocated
@param[in] SDT_TYPE The SDT type macro */
#define SDT_JSON_SERIALIZE(SDT_TYPE)                               \
  json_value *CONCAT(SDT_TYPE_FULL(SDT_TYPE),                      \
                     _toJSON)(const SDT_TYPE_FULL(SDT_TYPE) * x) { \
    json_value *obj = json_object_new(0);                          \
    SDT_TYPE##_ATTRIBUTES(SDT_TYPE, SDT_JSON_PUSH) return obj;     \
  }

/** @brief Create the deserialization function declaration
@param[in] SDT_TYPE The SDT type macro */
#define SDT_JSON_DESERIALIZE_H(SDT_TYPE) \
  extern SDT_TYPE_FULL(SDT_TYPE) *       \
      CONCAT(SDT_TYPE_FULL(SDT_TYPE), _fromJSON)(const json_value *x);

/** @brief Create the deserialization function \par
Following the example, the function would have the signature \code{.c}SDTExample
*SDTExample_fromJSON(const json_value *x);\endcode The newly created instance
will have to be manually deallocated
@param[in] SDT_TYPE The SDT type macro */
#define SDT_JSON_DESERIALIZE(SDT_TYPE)                                  \
  SDT_TYPE_FULL(SDT_TYPE) *                                             \
      CONCAT(SDT_TYPE_FULL(SDT_TYPE), _fromJSON)(const json_value *x) { \
    if (!x || x->type != json_object) return 0;                         \
    SDT_TYPE_INIT(SDT_TYPE, SDT_TYPE##_NEW_ARGS);                       \
    SDT_TYPE##_ATTRIBUTES(SDT_TYPE, SDT_JSON_PULL) return y;            \
  }

/** @} */

/** @defgroup hashmap_macros Hashmap
Macros for generating Hashmap-related functions
@{ */

/** @brief Define a global SDTHashmap
@param[in] X Name of the global variable */
#define SDT_DEFINE_HASHMAP_GLOBAL(X) SDTHashmap *X = NULL;

/** @brief Define a SDTHashmap "register" function declaration
@param[in] T Name of the SDT type (without the leading "SDT")
@param[in] X Name of the SDTHashmap global variable
@param[in] S Size of the SDTHashmap */
#define SDT_HASHMAP_REGISTER_H(T, X) \
  extern int SDT_register##T(SDT##T *x, const char *key);

/** @brief Define a SDTHashmap "register" function
@param[in] T Name of the SDT type (without the leading "SDT")
@param[in] X Name of the SDTHashmap global variable
@param[in] S Size of the SDTHashmap */
#define SDT_HASHMAP_REGISTER(T, X, S)               \
  int SDT_register##T(SDT##T *x, const char *key) { \
    if (!X) X = SDTHashmap_new(S);                  \
    if (SDTHashmap_put(X, key, x)) return 1;        \
    return 0;                                       \
  }

/** @brief Define a SDTHashmap "get" function declaration
@param[in] T Name of the SDT type (without the leading "SDT")
@param[in] X Name of the SDTHashmap global variable */
#define SDT_HASHMAP_GET_H(T, X) extern SDT##T *SDT_get##T(const char *key);

/** @brief Define a SDTHashmap "get" function
@param[in] T Name of the SDT type (without the leading "SDT")
@param[in] X Name of the SDTHashmap global variable */
#define SDT_HASHMAP_GET(T, X)                \
  SDT##T *SDT_get##T(const char *key) {      \
    return (X) ? SDTHashmap_get(X, key) : 0; \
  }

/** @brief Define a SDTHashmap "unregister" function declaration
@param[in] T Name of the SDT type (without the leading "SDT")
@param[in] X Name of the SDTHashmap global variable */
#define SDT_HASHMAP_UNREGISTER_H(T, X) \
  extern int SDT_unregister##T(const char *key);

/** @brief Define a SDTHashmap "unregister" function
@param[in] T Name of the SDT type (without the leading "SDT")
@param[in] X Name of the SDTHashmap global variable */
#define SDT_HASHMAP_UNREGISTER(T, X)       \
  int SDT_unregister##T(const char *key) { \
    if (!X) return 1;                      \
    if (SDTHashmap_del(X, key)) return 1;  \
    return 0;                              \
  }

/** @brief Define SDTHashmap related function declarations (register, get,
unregister)
@param[in] SDT_TYPE The SDT type macro */
#define SDT_DEFINE_HASHMAP_H(SDT_TYPE)                 \
  SDT_HASHMAP_REGISTER_H(SDT_TYPE, hashmap_##SDT_TYPE) \
  SDT_HASHMAP_GET_H(SDT_TYPE, hashmap_##SDT_TYPE)      \
  SDT_HASHMAP_UNREGISTER_H(SDT_TYPE, hashmap_##SDT_TYPE)

/** @brief Define a SDTHashmap and its correlated functions (register, get,
unregister)
@param[in] SDT_TYPE The SDT type macro
@param[in] S Size of the SDTHashmap */
#define SDT_DEFINE_HASHMAP(SDT_TYPE, S)                 \
  SDT_DEFINE_HASHMAP_GLOBAL(hashmap_##SDT_TYPE)         \
  SDT_HASHMAP_REGISTER(SDT_TYPE, hashmap_##SDT_TYPE, S) \
  SDT_HASHMAP_GET(SDT_TYPE, hashmap_##SDT_TYPE)         \
  SDT_HASHMAP_UNREGISTER(SDT_TYPE, hashmap_##SDT_TYPE)

/** @} */
/** @} */

#endif

#line 1 "src/SDTAnalysis.h"


/* Upstream source: src/SDTJSON.h */
#line 1 "src/SDTJSON.h"

/* Already included: json-builder/json-builder.h */

#line 1 "src/SDTJSON.h"


/** @file SDTJSON.h
@defgroup JSON SDTJSON.h: JSON
JSON utility functions
@{
*/

#ifndef SDT_JSON_H
#define SDT_JSON_H

#ifdef __cplusplus
extern "C" {
#endif

/** @brief Dump a JSON value to string
@param[in] x The JSON value
@return The string, or 0 on fail. Must be freed */
extern char *SDTJSON_dumps(const json_value *x);

/** @brief Dump a JSON value to string (packed)
@param[in] x The JSON value
@return The string, or 0 on fail. Must be freed */
extern char *SDTJSON_dumps_packed(const json_value *x);

/** @brief Dump a JSON value to file
@param[in] x The JSON value
@param[in] fpath The file path
@return 0 on success, 1 on error */
extern int SDTJSON_dump(const json_value *x, const char *fpath);

/** @brief Read JSON value from string
@param[in] s The string
@param[in] n The number of characters to read. If negative, all the string is
read up until the first NULL character
@return The JSON value pointer, or 0 on failure. Memory must be freed with
json_builder_free */
extern json_value *SDTJSON_reads(const char *s, int n);

/** @brief Read JSON value from file
@param[in] fpath The file path
@return The JSON value pointer, or 0 on failure. Memory must be freed with
json_builder_free */
extern json_value *SDTJSON_read(const char *fpath);

/** @brief Get the value of a field of a JSON object
@param[in] x The JSON object pointer
@param[in] key The field name
@return The JSON value pointer, or 0 on failure (x is not an object or no field
is found with the specified key) */
extern const json_value *SDTJSON_object_get_by_key(const json_value *x,
                                                   const char *key);

/** @brief Get the numeric value of a cell of a JSON array
@param[in] x The JSON array pointer
@param[in] idx The cell index
@param[in] dflt The default value
@return x[idx] as a double if x is an array and idx is a valid position with a
numeric value, otherwise dflt */
extern double SDTJSON_array_get_number(const json_value *x, unsigned int idx,
                                       double dflt);

/** @brief Deep copy of JSON value
@param[in] x The JSON value pointer
@return A deep copy of the JSON value */
extern json_value *SDTJSON_deepcopy(const json_value *value);

/* --- Macros -------------------------------------------------------------- */
#define _JSON_integer_FIELD integer
#define _JSON_double_FIELD dbl
#define _JSON_TYPE_FIELD(T) _JSON_##T##_FIELD

#define _JSON_integer_CFMT "%d"
#define _JSON_double_CFMT "%f"
#define _JSON_TYPE_CFMT(T) _JSON_##T##_CFMT

/** @brief Implement parameter setting from JSON
@param[in] TYPENAME SDT type name, without the leading `SDT`
@param[in] VAR Structure variable identifier
@param[in] JVAR JSON variable identifier
@param[in] CATTR C attribute name
@param[in] KEY JSON attribute key
@param[in] JTYPE JSON type */
#define _SDT_SET_PARAM_FROM_JSON(TYPENAME, VAR, JVAR, CATTR, KEY, JTYPE)   \
  {                                                                        \
    const json_value *v_##KEY = SDTJSON_object_get_by_key(JVAR, #KEY);     \
    if (v_##KEY && (v_##KEY->type == json_##JTYPE)) {                      \
      SDT##TYPENAME##_set##CATTR(VAR, v_##KEY->u._JSON_TYPE_FIELD(JTYPE)); \
    }                                                                      \
  }

/** @brief Implement double parameter setting from JSON
@param[in] TYPENAME SDT type name, without the leading `SDT`
@param[in] VAR Structure variable identifier
@param[in] JVAR JSON variable identifier
@param[in] CATTR C attribute name
@param[in] KEY JSON attribute key */
#define _SDT_SET_DOUBLE_FROM_JSON(TYPENAME, VAR, JVAR, CATTR, KEY)     \
  {                                                                    \
    const json_value *v_##KEY = SDTJSON_object_get_by_key(JVAR, #KEY); \
    if (v_##KEY) {                                                     \
      switch (v_##KEY->type) {                                         \
        case json_double:                                              \
          SDT##TYPENAME##_set##CATTR(VAR, v_##KEY->u.dbl);             \
          break;                                                       \
        case json_integer:                                             \
          SDT##TYPENAME##_set##CATTR(VAR, v_##KEY->u.integer);         \
          break;                                                       \
        default:                                                       \
          break;                                                       \
      }                                                                \
    }                                                                  \
  }

/** @brief Implement parameter getting from JSON
@param[in] VAR Structure variable identifier
@param[in] JVAR JSON variable identifier
@param[in] KEY JSON attribute key
@param[in] JTYPE JSON type */
#define _SDT_GET_PARAM_FROM_JSON(VAR, JVAR, KEY, JTYPE)                \
  {                                                                    \
    const json_value *v_##KEY = SDTJSON_object_get_by_key(JVAR, #KEY); \
    if (v_##KEY && (v_##KEY->type == json_##JTYPE)) {                  \
      VAR = v_##KEY->u._JSON_TYPE_FIELD(JTYPE);                        \
    }                                                                  \
  }

/** @brief Implement parameter setting from JSON for unsafe attributes
@param[in] TYPENAME SDT type name, without the leading `SDT`
@param[in] VAR Structure variable identifier
@param[in] JVAR JSON variable identifier
@param[in] CATTR C attribute name
@param[in] KEY JSON attribute key
@param[in] JTYPE JSON type
@param[in] UNSAFE Unsafe flag variable identifier */
#define _SDT_SET_UNSAFE_PARAM_FROM_JSON(TYPENAME, VAR, JVAR, CATTR, KEY,       \
                                        JTYPE, UNSAFE)                         \
  {                                                                            \
    const json_value *v_##KEY = SDTJSON_object_get_by_key(JVAR, #KEY);         \
    if (v_##KEY && (v_##KEY->type == json_##JTYPE)) {                          \
      if (SDT##TYPENAME##_get##CATTR(VAR) !=                                   \
          v_##KEY->u._JSON_TYPE_FIELD(JTYPE)) {                                \
        if (UNSAFE) {                                                          \
          SDT##TYPENAME##_set##CATTR(VAR, v_##KEY->u._JSON_TYPE_FIELD(JTYPE)); \
        } else {                                                               \
          SDT_LOGA(WARN,                                                       \
                   "Not setting parameter \"" #KEY                             \
                   "\" because it is unsafe.\n  Current: " _JSON_TYPE_CFMT(    \
                       JTYPE) "\n  JSON:    " _JSON_TYPE_CFMT(JTYPE) "\n",     \
                   SDT##TYPENAME##_get##CATTR(VAR),                            \
                   v_##KEY->u._JSON_TYPE_FIELD(JTYPE));                        \
        }                                                                      \
      }                                                                        \
    }                                                                          \
  }
/* ------------------------------------------------------------------------- */

#ifdef __cplusplus
};
#endif

#endif

/** @} */

#line 2 "src/SDTAnalysis.h"


/** @file SDTAnalysis.h
@defgroup analysis SDTAnalysis.h: Sound analysis tools
Tools for the extraction of low level audio descriptors,
specifically tailored for the analysis of vocal imitations
and the vocal control of SDT models in the SkAT-VG project.
@{ */

#ifndef SDT_ANALYSIS_H
#define SDT_ANALYSIS_H

#ifdef __cplusplus
extern "C" {
#endif

/** @defgroup zerocrossing Zero crossing rate
Zero crossing rate signal analyzer.
@{ */

/** @brief Opaque data structure for a zero crossing rate detector object. */
typedef struct SDTZeroCrossing SDTZeroCrossing;

#define SDT_ZEROCROSSING_SIZE_DEFAULT 1024

/** @brief Instantiates a zero crossing rate detector.
@param[in] size Size of the analysis window, in samples
@return Pointer to the new instance */
extern SDTZeroCrossing *SDTZeroCrossing_new(unsigned int size);

/** @brief Destroys a zero crossing rate detector.
@param[in] x Pointer to the instance to destroy */
extern void SDTZeroCrossing_free(SDTZeroCrossing *x);

/** @brief Deep-copies a zero crossing rate detector.
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTZeroCrossing *SDTZeroCrossing_copy(SDTZeroCrossing *dest,
                                             const SDTZeroCrossing *src,
                                             unsigned char unsafe);

/** @brief Registers a zero crossing rate detector into the zero crossing rate
detectors list with a unique ID.
@param[in] x Zero crossing rate detector instance to register
@param[in] key Unique ID assigned to the zero crossing rate detector instance
@return Zero on success, otherwise one */
extern int SDT_registerZeroCrossing(SDTZeroCrossing *x, const char *key);

/** @brief Queries the zero crossing rate detectors list by its unique ID.
If a zero crossing rate detector with the ID is present, a pointer to the zero
crossing rate detector is returned. Otherwise, a NULL pointer is returned.
@param[in] key Unique ID assigned to the zero crossing rate detector instance
@return Zero crossing rate detector instance pointer */
extern SDTZeroCrossing *SDT_getZeroCrossing(const char *key);

/** @brief Unregisters a zero crossing rate detector from the zero crossing rate
detectors list. If a zero crossing rate detector with the given ID is present,
it is unregistered from the list.
@param[in] key Unique ID of the zero crossing rate detector instance to
unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterZeroCrossing(const char *key);

/** @brief Gets the size of the analysis window.
@param[in] x Pointer to the instance
@return Size of the analysis window, in samples */
extern unsigned int SDTZeroCrossing_getSize(const SDTZeroCrossing *x);

/** @brief Gets the analysis window overlapping ratio.
@param[in] x Pointer to the instance
@return Overlap ratio [0.0, 1.0] */
extern double SDTZeroCrossing_getOverlap(const SDTZeroCrossing *x);

/** @brief Represent a zero crossing rate detector as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTZeroCrossing_toJSON(const SDTZeroCrossing *x);

/** @brief Initialize a zero crossing rate detector from a JSON object.
@param[in] x JSON object
@return Pointer to the instance */
extern SDTZeroCrossing *SDTZeroCrossing_fromJSON(const json_value *x);

/** @brief Set parameters of a zero crossing rate detector from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTZeroCrossing *SDTZeroCrossing_setParams(SDTZeroCrossing *x,
                                                  const json_value *j,
                                                  unsigned char unsafe);

/** @brief Sets the size of the analysis window, in samples.
This function allocates memory and should not be called inside a DSP cycle.
@param[in] x Pointer to the instance
@param[in] f Size of the analysis window, in samples */
extern void SDTZeroCrossing_setSize(SDTZeroCrossing *x, unsigned int f);

/** @brief Sets the analysis window overlapping ratio.
Accepted values go from 0.0 to 1.0, with 0.0 meaning no overlap
and 1.0 meaning total overlap.
@param[in] x Pointer to the instance
@param[in] f Overlap ratio [0.0, 1.0] */
extern void SDTZeroCrossing_setOverlap(SDTZeroCrossing *x, double f);

/** @brief Signal processing routine.
Call this function at sample rate to perform signal analysis.
@param[in] x Pointer to the instance
@param[out] out Pointer to a double containing the algorithm output
@param[in] in Input sample
@return 1 if output available (analysis window full), 0 otherwise  */
extern int SDTZeroCrossing_dsp(SDTZeroCrossing *x, double *out, double in);

/** @} */

/** @defgroup myoelastic Myoelastic features extractor
Extracts amount and frequency of slow amplitude variations in the signal.
Specifically designed for the detection of myoelastic activity in vocal input.
@{ */

/** @brief Opaque data structure for a myoelastic feature extractor object. */
typedef struct SDTMyoelastic SDTMyoelastic;

/** @brief Instantiates a myoelastic feature extractor.
@return Pointer to the new instance */
extern SDTMyoelastic *SDTMyoelastic_new();

/** @brief Destroys a myoelastic feature extractor.
@param[in] x Pointer to the instance to destroy */
extern void SDTMyoelastic_free(SDTMyoelastic *x);

/** @brief Deep-copies a myoelastic feature extractor.
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTMyoelastic *SDTMyoelastic_copy(SDTMyoelastic *dest,
                                         const SDTMyoelastic *src,
                                         unsigned char unsafe);

/** @brief Update inner filters. Call this function whenever you change the SDT
sample rate or one or more frequency parameters of this structure
@param[in] x Pointer to the instance to update */
extern void SDTMyoelastic_update(SDTMyoelastic *x);

/** @brief Registers a myoelastic feature extractor into the myoelastic feature
extractors list with a unique ID.
@param[in] x Myoelastic feature extractor instance to register
@param[in] key Unique ID assigned to the myoelastic feature extractor instance
@return Zero on success, otherwise one */
extern int SDT_registerMyoelastic(SDTMyoelastic *x, const char *key);

/** @brief Queries the myoelastic feature extractors list by its unique ID.
If a myoelastic feature extractor with the ID is present, a pointer to the
myoelastic feature extractor is returned. Otherwise, a NULL pointer is returned.
@param[in] key Unique ID assigned to the myoelastic feature extractor instance
@return Myoelastic feature extractor instance pointer */
extern SDTMyoelastic *SDT_getMyoelastic(const char *key);

/** @brief Unregisters a myoelastic feature extractor from the myoelastic
feature extractors list. If a myoelastic feature extractor with the given ID is
present, it is unregistered from the list.
@param[in] key Unique ID of the myoelastic feature extractor instance to
unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterMyoelastic(const char *key);

/** @brief Gets the DC offset cutoff.
@param[in] x Pointer to the instance
@return DC offset cutoff, in Hz */
extern double SDTMyoelastic_getDcFrequency(const SDTMyoelastic *x);

/** @brief Gets the low frequency cutoff.
@param[in] x Pointer to the instance
@return Low frequency cutoff, in Hz */
extern double SDTMyoelastic_getLowFrequency(const SDTMyoelastic *x);

/** @brief Gets the high frequency cutoff.
@param[in] x Pointer to the instance
@return High frequency cutoff, in Hz */
extern double SDTMyoelastic_getHighFrequency(const SDTMyoelastic *x);

/** @brief Gets the amplitude threshold of the input gate.
@param[in] x Pointer to the instance
@return Amplitude threshold */
extern double SDTMyoelastic_getThreshold(const SDTMyoelastic *x);

/** @brief Represent a myoelastic feature extractor as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTMyoelastic_toJSON(const SDTMyoelastic *x);

/** @brief Initialize a myoelastic feature extractor from a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern SDTMyoelastic *SDTMyoelastic_fromJSON(const json_value *x);

/** @brief Set parameters of a myoelastic feature extractor from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTMyoelastic *SDTMyoelastic_setParams(SDTMyoelastic *x,
                                              const json_value *j,
                                              unsigned char unsafe);

/** @brief Sets the DC offset cutoff.
@param[in] x Pointer to the instance
@param[in] f DC offset cutoff, in Hz */
extern void SDTMyoelastic_setDcFrequency(SDTMyoelastic *x, double f);

/** @brief Sets the low frequency cutoff.
@param[in] x Pointer to the instance
@param[in] f Low frequency cutoff, in Hz */
extern void SDTMyoelastic_setLowFrequency(SDTMyoelastic *x, double f);

/** @brief Sets the high frequency cutoff.
@param[in] x Pointer to the instance
@param[in] f High frequency cutoff, in Hz */
extern void SDTMyoelastic_setHighFrequency(SDTMyoelastic *x, double f);

/** @brief Sets the amplitude threshold of the input gate.
Myoelastic activity is not computed for signals whose amplitude is below this
thresold.
@param[in] x Pointer to the instance
@param[in] f Amplitude threshold */
extern void SDTMyoelastic_setThreshold(SDTMyoelastic *x, double f);

/** @brief Signal processing routine.
Call this function at sample rate to perform signal analysis.
@param[in] x Pointer to the instance
@param[out] outs Pointer to an array of four doubles containing the algorithm
output (slow myoelastic amount and frequency, fast myoelastic amount and
frequency)
@param[in] in Input sample
@return 1 if output available, 0 otherwise */
extern int SDTMyoelastic_dsp(SDTMyoelastic *x, double *outs, double in);

/** @} */

/** @defgroup spectralfeats Spectral audio descriptors
Spectral features extractor: statistical moments (centroid, spread, skewness,
kurtosis), spectral flatness, spectral flux and an onset detection function
based on rectified, whitened spectral flux.
@{ */

/** @brief Opaque data structure for a spectral features extractor. */
typedef struct SDTSpectralFeats SDTSpectralFeats;

#define SDT_SPECTRALFEATS_SIZE_DEFAULT 1024

/** @brief Instantiates a spectral features extractor.
@param[in] size Size of the analysis window, in samples
@return Pointer to the new instance */
extern SDTSpectralFeats *SDTSpectralFeats_new(unsigned int size);

/** @brief Destroys a spectral features extractor.
@param[in] x Pointer to the instance to destroy */
extern void SDTSpectralFeats_free(SDTSpectralFeats *x);

/** @brief Deep-copies a spectral feature extractor.
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTSpectralFeats *SDTSpectralFeats_copy(SDTSpectralFeats *dest,
                                               const SDTSpectralFeats *src,
                                               unsigned char unsafe);

/** @brief Registers a spectral feature extractor into the spectral feature
extractors list with a unique ID.
@param[in] x Spectral feature extractor instance to register
@param[in] key Unique ID assigned to the spectral feature extractor instance
@return Zero on success, otherwise one */
extern int SDT_registerSpectralFeats(struct SDTSpectralFeats *x,
                                     const char *key);

/** @brief Queries the spectral feature extractors list by its unique ID.
If a spectral feature extractor with the ID is present, a pointer to the
spectral feature extractor is returned. Otherwise, a NULL pointer is returned.
@param[in] key Unique ID assigned to the spectral feature extractor instance
@return Spectral feature extractor instance pointer */
extern SDTSpectralFeats *SDT_getSpectralFeats(const char *key);

/** @brief Unregisters a spectral feature extractor from the spectral
feature extractors list. If a spectral feature extractor with the given ID is
present, it is unregistered from the list.
@param[in] key Unique ID of the spectral feature extractor instance to
unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterSpectralFeats(const char *key);

/** @brief Gets the size of the analysis window, in samples.
@param[in] x Pointer to the instance
@return Size of the analysis window, in samples */
extern unsigned int SDTSpectralFeats_getSize(const SDTSpectralFeats *x);

/** @brief Gets the analysis window overlapping ratio.
@param[in] x Pointer to the instance
@return Analysis window overlapping ratio */
extern double SDTSpectralFeats_getOverlap(const SDTSpectralFeats *x);

/** @brief Gets the lower frequency bound for spectral analysis.
@param[in] x Pointer to the instance
@return Lower frequency bound for spectral analysis */
extern double SDTSpectralFeats_getMinFreq(const SDTSpectralFeats *x);

/** @brief Gets the upper frequency bound for spectral analysis.
@param[in] x Pointer to the instance
@return Upper frequency bound for spectral analysis */
extern double SDTSpectralFeats_getMaxFreq(const SDTSpectralFeats *x);

/** @brief Sets the size of the analysis window, in samples.
This function allocates memory and should not be called inside a DSP cycle.
@param[in] x Pointer to the instance
@param[in] f Size of the analysis window, in samples */
extern void SDTSpectralFeats_setSize(SDTSpectralFeats *x, unsigned int f);

/** @brief Sets the analysis window overlapping ratio.
Accepted values go from 0.0 to 1.0, with 0.0 meaning no overlap
and 1.0 meaning total overlap.
@param[in] x Pointer to the instance
@param[in] f Overlap ratio [0.0, 1.0] */
extern void SDTSpectralFeats_setOverlap(SDTSpectralFeats *x, double f);

/** @brief Sets the lower frequency bound for spectral analysis.
Spectral bins below this frequency are ignored in the audio descriptors
computation.
@param[in] x Pointer to the instance
@param[in] f Minimum analyzed frequency, in Hz */
extern void SDTSpectralFeats_setMinFreq(SDTSpectralFeats *x, double f);

/** @brief Sets the upper frequency bound for spectral analysis.
Spectral bins above this frequency are ignored in the audio descriptors
computation. Specify a negative frequency to include all frequency bins above
the minimum.
@param[in] x Pointer to the instance
@param[in] f Maximum analyzed frequency, in Hz */
extern void SDTSpectralFeats_setMaxFreq(SDTSpectralFeats *x, double f);

/** @brief Signal processing routine.
Call this function for each sample to perform signal analysis.
@param[in] x Pointer to the instance
@param[out] outs Pointer to an array of seven doubles, containing the algorithm
outputs. Array members represent the following information respectively:
-# Spectral centroid,
-# Spectral spread,
-# Spectral skewness,
-# Spectral kurtosis,
-# Spectral flatness,
-# Spectral flux,
-# Onset detection function (rectified and whitened spectral flux).
@param[in] in Input sample
@return 1 if output available (analysis window full), 0 otherwise */
extern int SDTSpectralFeats_dsp(SDTSpectralFeats *x, double *outs, double in);

/** @brief Represent a spectral feature extractor as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTSpectralFeats_toJSON(const SDTSpectralFeats *x);

/** @brief Initialize a spectral feature extractor from a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern SDTSpectralFeats *SDTSpectralFeats_fromJSON(const json_value *x);

/** @brief Set parameters of a spectral feature extractor from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTSpectralFeats *SDTSpectralFeats_setParams(SDTSpectralFeats *x,
                                                    const json_value *j,
                                                    unsigned char unsafe);

/** @} */

/** @defgroup pitch Fundamental frequency estimator
The pitch detection algorithm implemented in this object
is discussed in the paper "A smarter way to find pitch"
by Philip McLeod and Geoff Wyvill (2005) and it is based
on the NSDF (Normalized Squared Differences Function),
a close relative of the autocorrelation function.
@{ */

/** @brief Opaque data structure for a fundamental frequency estimator. */
typedef struct SDTPitch SDTPitch;

#define SDT_PITCH_SIZE_DEFAULT 1024

/** @brief Instantiates a fundamental frequency estimator object.
@param[in] size Size of the analysis window, in samples
@return Pointer to the new instance */
extern SDTPitch *SDTPitch_new(unsigned int size);

/** @brief Destroys a fundamental frequency estimator instance.
@param[in] x Pointer to the instance to destroy */
extern void SDTPitch_free(SDTPitch *x);

/** @brief Gets the size of the analysis window.
@param[in] x Pointer to the instance
@return Size of the analysis window, in samples */
extern unsigned int SDTPitch_getSize(const SDTPitch *x);

/** @brief Gets the analysis window overlapping ratio.
@param[in] x Pointer to the instance
@return Overlap ratio [0.0, 1.0] */
extern double SDTPitch_getOverlap(const SDTPitch *x);

/** @brief Gets the peak detection tolerance.
@param[in] x Pointer to the instance
@param[in] f Pitch estimation tolerance [0.0, 1.0] */
extern double SDTPitch_getTolerance(const SDTPitch *x);

/** @brief Deep-copies a fundamental frequency estimator.
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTPitch *SDTPitch_copy(SDTPitch *dest, const SDTPitch *src,
                               unsigned char unsafe);

/** @brief Registers a fundamental frequency estimator into the fundamental
frequency estimators list with a unique ID.
@param[in] x Fundamental frequency estimator instance to register
@param[in] key Unique ID assigned to the fundamental frequency estimator
@return Zero on success, otherwise one */
extern int SDT_registerPitch(SDTPitch *x, const char *key);

/** @brief Queries the fundamental frequency estimators list by its unique ID.
If a fundamental frequency estimator with the ID is present, a pointer to the
fundamental frequency estimator is returned. Otherwise, a NULL pointer is
returned.
@param[in] key Unique ID assigned to the fundamental frequency estimator
instance
@return Fundamental frequency estimator instance pointer */
extern SDTPitch *SDT_getPitch(const char *key);

/** @brief Unregisters a fundamental frequency estimators from the spectral
feature extractors list. If a fundamental frequency estimators with the given ID
is present, it is unregistered from the list.
@param[in] key Unique ID of the fundamental frequency estimators instance to
unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterPitch(const char *key);

/** @brief Sets the size of the analysis window, in samples.
This function allocates memory and should not be called inside a DSP cycle.
@param[in] x Pointer to the instance
@param[in] f Size of the analysis window, in samples */
extern void SDTPitch_setSize(SDTPitch *x, unsigned int f);

/** @brief Sets the analysis window overlapping ratio.
Accepted values go from 0.0 to 1.0, with 0.0 meaning no overlap
and 1.0 meaning total overlap.
@param[in] x Pointer to the instance
@param[in] f Overlap ratio [0.0, 1.0] */
extern void SDTPitch_setOverlap(SDTPitch *x, double f);

/** @brief Sets the peak detection tolerance.
Always choosing the greatest NSDF peak as pitch estimation
sometimes leads to wrong octave detection errors.
To overcome this problem, some tolerance is introduced
in the peak detection algorithm.
The chosen NSDF peak is the one with lowest frequency
among those with value close enough to the global maximum.
A value of 0.0 always selects the global maximum,
while a value of 1.0 always selects the last NSDF peak.
@param[in] x Pointer to the instance
@param[in] f Pitch estimation tolerance [0.0, 1.0] */
extern void SDTPitch_setTolerance(SDTPitch *x, double f);

/** @brief Signal processing routine.
Call this function for each sample to perform signal analysis.
@param[in] x Pointer to the instance
@param[out] outs Pointer to an array of two doubles, containing the algorithm
outputs. Array members represent the following information respectively:
-# Estimated pitch (Hz),
-# Pitch clarity [0.0, 1.0].
@param[in] in Input sample
@return 1 if output available (analysis window full), 0 otherwise */
extern int SDTPitch_dsp(SDTPitch *x, double *outs, double in);

/** @brief Represent a fundamental frequency estimator as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTPitch_toJSON(const SDTPitch *x);

/** @brief Initialize a fundamental frequency estimator from a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern SDTPitch *SDTPitch_fromJSON(const json_value *x);

/** @brief Set parameters of a fundamental frequency estimator from a JSON
object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTPitch *SDTPitch_setParams(SDTPitch *x, const json_value *j,
                                    unsigned char unsafe);

/** @} */

#ifdef __cplusplus
};
#endif

#endif

/** @} */

#line 1 "src/SDTAnalysis.c"


#include <math.h>
#include <stdlib.h>

/* Upstream source: src/SDTCommon.h */
#line 1 "src/SDTCommon.h"
/** @mainpage
 * The 'Sound Design Toolkit' (SDT) is an open-source (GPLv3) framework for
 * ecologically founded sound synthesis and design. Think of it as a virtual
 * Foley-box!
 * It can simulate various acoustic phenomena arising from solid interactions
 * (e.g. collision, rubbing, rolling, scraping), liquids (e.g. dripping,
 * streaming water), gasses (e.g. explosions, blowing wind), and machines (e.g.
 * combustion engines, electric motors).
 * The library consists of physically informed sound synthesis models, audio
 * processing algorithms and analysis routines.
 *
 * The SDT is mainly aimed at research and education in 'Sonic Interaction
 *Design' (SID), but it's been successfully used in musical contexts as well.
 *
 * The SDT sound synthesis algorithms have been implemented according to three
 * main points:
 * 1. auditory perceptual relevance;
 * 2. cartoonification, i.e. simplification and exaggeration of the underlying
 * physics in order to increase both computational efficiency and perceptual
 * clarity;
 * 3. parametric temporal control, which ensures appropriate, natural and
 * expressive articulations of sonic processes.
 *
 * Developed with the contribution of the following EU-projects:
 *    2001-2003 'SOb' http://www.soundobject.org/
 *    2006-2009 'CLOSED' http://closed.ircam.fr/
 *    2008-2011 'NIW' http://www.soundobject.org/niw/
 *    2014-2016 'SkAT-VG' http://www.skatvg.eu/
 *
 * Authors and contributors (either programmers or designers) in alphabetical
 * order:
 *    Federico Avanzini (federico.avanzini@di.unimi.it)
 *    Stefano Baldan (singintime@gmail.com)
 *    Nicola Bernardini
 *    Gianpaolo Borin
 *    Carlo Drioli (carlo.drioli@uniud.it)
 *    Stefano Delle Monache (s.dellemonache@tudelft.nl)
 *    Delphine Devallez
 *    Federico Fontana (federico.fontana@uniud.it)
 *    Laura Ottaviani
 *    Stefano Papetti (stefano.papetti@zhdk.ch)
 *    Pietro Polotti (pietro.polotti@conts.it)
 *    Matthias Rath
 *    Davide Rocchesso (davide.rocchesso@unipa.it)
 *    Stefania Serafin (sts@create.aau.dk)
 *    Marco Tiraboschi (marco.tiraboschi@unimi.it)
 *
 * Contact: SoundDesignToolkit@gmail.com
 *
 * This file is part of the Sound Design Toolkit (SDT).
 *
 * The SDT is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * The SDT is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with the SDT.  If not, see <https://www.gnu.org/licenses/>.
 *
 * The official SDT distribution contains copy of the GNU General Public License
 * in the file COPYING.txt
 *****************************************************************************/

/** @file SDTCommon.h
@defgroup common SDTCommon.h: Common variables and functions
Macros, variables and functions commonly used by all the SDT objects.
SDTCommon.h should always be included when using other SDT modules.
@{ */

#ifndef SDT_COMMON_H
#define SDT_COMMON_H

/** @brief SDT version number */
#define SDT_ver 83.0.0
/** @brief Value of Pi */
#define SDT_PI 3.141592653589793
/** @brief Value of 2 * Pi */
#define SDT_TWOPI 6.283185307179586
/** @brief Euler number */
#define SDT_EULER 2.718281828459045
/** @brief Square root of 2 */
#define SDT_SQRT2 1.4142135623730951
/** @brief Mach 1, speed of sound in air under normal atmospheric conditions
 * (m/s) */
#define SDT_MACH1 340.29
/** @brief Earth gravity (N/Kg) */
#define SDT_EARTH 9.81
/** @brief One millionth, small value often used instead of 0 to avoid division
 * errors */
#define SDT_MICRO 0.000001
/** @brief Gain factor roughly corresponding to a -90dB attenuation */
#define SDT_QUIET 0.00003

/** @brief Log levels for SDT */
typedef enum SDTLogLevel {
  SDT_LOG_LEVEL_QUIET = -1,
  SDT_LOG_LEVEL_ERROR = 0,
  SDT_LOG_LEVEL_WARN = 1,
  SDT_LOG_LEVEL_INFO = 2,
  SDT_LOG_LEVEL_DEBUG = 3,
  SDT_LOG_LEVEL_VERBOSE = 4,
} SDTLogLevel;

/** @brief Maximum string length for logging */
#define MAXSDTSTRING 1024

/** @brief Print a log message.
@param[in] level Log level
@param[in] file File name
@param[in] line Code line in file
#param[in] func Function name
@param[in] fmt C string that contains a format string that follows the same
specifications as format in printf */
extern int SDT_log(int level, const char *file, unsigned int line,
                   const char *func, const char *fmt, ...);

/** @brief Sets the message-logger function.
@param[in] level Log level
@param[in] print_func Message-logger function
@param[in] newline Whether the logger automatically inserts newlines */
extern void SDT_setLogger(int level, int (*print_func)(const char *, ...),
                          int newline);

/** @brief Gets the message-logger function.
@param[in] level Log level
@param[out] newline Whether the logger automatically inserts newlines
@return Message-logger function */
extern int (*SDT_getLogger(int level, int *newline))(const char *, ...);

/** @brief Gets the log-level from the environment variable `SDT_LOG_LEVEL`.

For efficiency, the environment variable is read only on the first invocation of
this function. Valid values are:
`QUIET`, `ERROR`, `WARN`, `INFO` (default), `DEBUG`, `VERBOSE`
@return Log level */
extern int SDT_getLogLevelFromEnv();

/** @brief Convenience function for printing on the standard error
@param[in] fmt C string that contains a format string that follows the same
specifications as format in printf */
extern int SDT_eprintf(const char *fmt, ...);

// Default is DEBUG
#ifndef SDT_ERROR
#ifndef SDT_WARN
#ifndef SDT_INFO
#ifndef SDT_DEBUG
#ifndef SDT_VERBOSE
#define SDT_DEBUG
#endif
#endif
#endif
#endif
#endif

#ifdef SDT_VERBOSE
/** @brief Conditionally include code in verbose or non-verbose build
@param[in] X Code to include in verbose builds
@param[in] Y Code to include in non-verbose builds */
#define SDT_VERBOSE_IF_ELSE(X, Y) X
#ifndef SDT_DEBUG
#define SDT_DEBUG
#endif
#else
/** @brief Conditionally include code in verbose or non-verbose build
@param[in] X Code to include in debug builds
@param[in] Y Code to include in non-debug builds */
#define SDT_VERBOSE_IF_ELSE(X, Y) Y
#endif

#ifdef SDT_DEBUG
/** @brief Conditionally include code in debug or non-debug build
@param[in] X Code to include in debug builds
@param[in] Y Code to include in non-debug builds */
#define SDT_DEBUG_IF_ELSE(X, Y) X
#ifndef SDT_INFO
#define SDT_INFO
#endif
#else
/** @brief Conditionally include code in debug or non-debug build
@param[in] X Code to include in debug builds
@param[in] Y Code to include in non-debug builds */
#define SDT_DEBUG_IF_ELSE(X, Y) Y
#endif

#ifdef SDT_INFO
/** @brief Conditionally include code in info or non-info build
@param[in] X Code to include in info builds
@param[in] Y Code to include in non-info builds */
#define SDT_INFO_IF_ELSE(X, Y) X
#ifndef SDT_WARN
#define SDT_WARN
#endif
#else
/** @brief Conditionally include code in info or non-info build
@param[in] X Code to include in info builds
@param[in] Y Code to include in non-info builds */
#define SDT_INFO_IF_ELSE(X, Y) Y
#endif

#ifdef SDT_WARN
/** @brief Conditionally include code in warn or non-warn build
@param[in] X Code to include in warn builds
@param[in] Y Code to include in non-warn builds */
#define SDT_WARN_IF_ELSE(X, Y) X
#ifndef SDT_ERROR
#define SDT_ERROR
#endif
#else
/** @brief Conditionally include code in warn or non-warn build
@param[in] X Code to include in warn builds
@param[in] Y Code to include in non-warn builds */
#define SDT_WARN_IF_ELSE(X, Y) Y
#endif

/** @brief Conditionally include code in error or non-error build
@param[in] X Code to include in error builds
@param[in] Y Code to include in non-error builds */
#define SDT_ERROR_IF_ELSE(X, Y) X

#ifdef SDT_DEBUG
#ifndef SDT_MEMORYTRACK_INCLUDE

/* Upstream source: src/SDTMemoryTrack.h */
#line 1 "src/SDTMemoryTrack.h"
// Include in debug mode only
#ifdef SDT_DEBUG

#include <stdio.h>
#include <stdlib.h>

/* Already included: src/SDTCommon.h */

#line 7 "src/SDTMemoryTrack.h"


/** @file SDTMemoryTrack.h
@defgroup MemoryTrack SDTMemoryTrack.h: Memory tracking utilities
Functions and structures to track memory leaks
@{
*/

#ifndef SDT_MEMORYTRACK_H
#define SDT_MEMORYTRACK_H

#ifdef __cplusplus
extern "C" {
#endif

/** @brief Warn if SDT's memory is not empty
@return Zero if empty, non-zero otherwise */
extern int _SDT_arenaWarnNonEmpty();

/** @brief Reset SDT's memory trace */
extern void _SDT_resetArena();

/** @brief Get SDT's current memory trace size */
extern size_t _SDT_currentArena();

/** @brief Get SDT's current number of objects in the memory trace */
extern size_t _SDT_currentArenaLength();

/** @brief SDT's tracking malloc
@param[in] size Memory size to allocate
@param[in] file File where call to malloc happens
@param[in] line Line where call to malloc happens
@param[in] func Function where call to malloc happens
@return Pointer to the allocated memory */
extern void* _SDT_mallocTrack(size_t size, const char* file, unsigned int line,
                              const char* func);

/** @brief SDT's tracking calloc
@param[in] count Number of elements to allocate
@param[in] size Size of each element
@param[in] file File where call to malloc happens
@param[in] line Line where call to malloc happens
@param[in] func Function where call to malloc happens
@return Pointer to the allocated memory */
extern void* _SDT_callocTrack(size_t count, size_t size, const char* file,
                              unsigned int line, const char* func);

/** @brief SDT's tracking free
@param[in] p Pointer to the allocated memory to free
@param[in] file File where call to free happens
@param[in] line Line where call to free happens
@param[in] func Function where call to free happens */
extern void _SDT_freeTrack(void* p, const char* file, unsigned int line,
                           const char* func);

#define malloc(X) _SDT_mallocTrack(X, __FILE__, __LINE__, __func__)
#define calloc(C, S) _SDT_callocTrack(C, S, __FILE__, __LINE__, __func__)
#define free(X) _SDT_freeTrack(X, __FILE__, __LINE__, __func__)

#ifdef __cplusplus
};
#endif

#endif

/** @} */
#endif

#line 228 "src/SDTCommon.h"

#endif
#endif

/** @brief Exclude wrapped code from any build with log level below LEVEL
@param[in] LEVEL Minimum level for code inclusion
@param[in] X Conditional code */
#define SDT_ONLY_IN_LEVEL(LEVEL, X) \
  { SDT_##LEVEL##_IF_ELSE(X;, ) }

/** @brief Log message in any build with log level below LEVEL
@param[in] LEVEL Minimum level for logging
@param[in] MSG C string */
#define SDT_LOG(LEVEL, MSG)                                                   \
  SDT_ONLY_IN_LEVEL(LEVEL, SDT_log(SDT_LOG_LEVEL_##LEVEL, __FILE__, __LINE__, \
                                   __func__, MSG))

/** @brief Log message in any build with log level below LEVEL
@param[in] LEVEL Minimum level for logging
@param[in] MSG C string */
#define SDT_LOGA(LEVEL, FMT, ...)                                             \
  SDT_ONLY_IN_LEVEL(LEVEL, SDT_log(SDT_LOG_LEVEL_##LEVEL, __FILE__, __LINE__, \
                                   __func__, FMT, __VA_ARGS__))

// --- EMPTY MACRO ARGUMENT DETECTOR ------------------------------------------
// Adapted from
// https://gustedt.wordpress.com/2010/06/08/detect-empty-macro-arguments
#define _SDT_ARG3(X, Y, Z, ...) Z
#define _SDT_HAS_COMMA(...) _SDT_ARG3(__VA_ARGS__, 1, 0)
#define _SDT_TRIGGER_PARENTHESIS_(...) ,
#define _SDT_IS_EMPTY_CASE_0001 ,
#define _SDT_GLUE5(A, B, C, D, E) A##B##C##D##E
#define _SDT_IS_EMPTY_(A, B, C, D) \
  _SDT_HAS_COMMA(_SDT_GLUE5(_SDT_IS_EMPTY_CASE_, A, B, C, D))
#define _SDT_IS_EMPTY(...)                                   \
  _SDT_IS_EMPTY_(                                            \
      _SDT_HAS_COMMA(__VA_ARGS__),                           \
      _SDT_HAS_COMMA(_SDT_TRIGGER_PARENTHESIS_ __VA_ARGS__), \
      _SDT_HAS_COMMA(__VA_ARGS__(/*empty*/)),                \
      _SDT_HAS_COMMA(_SDT_TRIGGER_PARENTHESIS_ __VA_ARGS__(/*empty*/)))
// ----------------------------------------------------------------------------

/** @brief Convenience macro for looping through doubling memory sizes
@param[in] MINEXP Base-2 logarithm of minimum memory size
@param[in] MAXEXP Base-2 logarithm of maximum memory size
@param[in] MEMVAR Variable name for memory pointer
@param[in] SIZEVAR Variable name for memory size
@param[in] TRY Code to try at each iteration. Lvalue is the success condition
@param[in] WHENTRUE Code to execute on success
@param[in] IFALLFAILS Code to execute if every iteration
fails (e.g. raise an error) */
#define _SDT_ITERATIVE_MEMORY_DOUBLING(MINEXP, MAXEXP, MEMVAR, SIZEVAR, TRY, \
                                       WHENTRUE, IFALLFAILS)                 \
  {                                                                          \
    unsigned int e;                                                          \
    size_t SIZEVAR = 0;                                                      \
    for (e = MINEXP; e < MAXEXP; ++e) {                                      \
      SIZEVAR = ((size_t)1) << e;                                            \
      void *MEMVAR = malloc(SIZEVAR);                                        \
      if (!(TRY)) {                                                          \
        free(MEMVAR);                                                        \
        continue;                                                            \
      }                                                                      \
      WHENTRUE                                                               \
    }                                                                        \
    if (e >= MAXEXP) {                                                       \
      IFALLFAILS                                                             \
    }                                                                        \
  }

#ifdef __cplusplus
extern "C" {
#endif

/** @brief Sampling frequency (Hz) */
extern double SDT_sampleRate;

/** @brief Sampling period (s) */
extern double SDT_timeStep;

/** @brief Sets the sample rate.
@param[in] sampleRate Sample rate (Hz). */
extern void SDT_setSampleRate(double sampleRate);

/** @brief Returns the index of the maximum value in an
array of data
@param[in] x Pointer to the data array
@param[in] n Length of the data array
@param[out] maxOut If not null, writes the maximum value to
the pointed variable
@return Index of the maximum value in the array */
extern unsigned int SDT_argMax(double *x, unsigned int n, double *maxOut);

/** @brief Returns the index of the minimum value in an
array of data
@param[in] x Pointer to the data array
@param[in] n Length of the data array
@param[out] minOut If not null, writes the maximum value to
the pointed variable
@return Index of the minimum value in the array */
extern unsigned int SDT_argMin(double *x, unsigned int n, double *minOut);

/** @brief Returns the arithmetic mean of an array of
values
@param[in] x Pointer to the data array
@param[in] n Length of the data array
@return Arithmetic mean of the array */
extern double SDT_average(double *x, unsigned int n);

/** @brief Reverses the bit order of an unsigned integer of
given bit length.
@param[in] u Input value
@param[in] bits Number of bits to reverse
@return Unsigned integer with reversed bits */
extern unsigned int SDT_bitReverse(unsigned int u, unsigned int bits);

/** @brief Applies a Blackman window to a chunk of samples.
Applies a Blackman window to a chunk of samples.
@param[in,out] sig samples to window
@param[in] n window size */
extern void SDT_blackman(double *sig, int n);

/** @brief Clips an integer value.
Limits the range of an integer value between a given lower
bound and upper bound.
@param[in] x Integer value to clip
@param[in] min Lower limit
@param[in] max Upper limit
@return Clipped integer value */
extern long SDT_clip(long x, long min, long max);

/** @brief Exponential random number generator.
Generates random numbers, following an exponential
distribution.
@param[in] lambda Rate of the exponential distribution.
@return Randomly generated value [0.0, +inf] */
extern double SDT_expRand(double lambda);

/** @brief Clips a floating point value.
Limits the range of a floating point value between a given
lower bound and upper bound.
@param[in] x Floating point value to clip
@param[in] min Lower limit
@param[in] max Upper limit
@return Clipped floating point value */
extern double SDT_fclip(double x, double min, double max);

/** @brief Uniform random number generator.
Generates random numbers, following a uniform distribution.
@return Randomly generated value [0.0, 1.0] */
extern double SDT_frand();

/** @brief One-dimensional Gaussian kernel.
One-dimensional Gaussian kernel. The Gaussian function is
computed in the
[-1,1] interval with 0 mean and the given standard
deviation. The output is normalized so that the sum of all
samples is equal to 1.
@param[out] x pointer to the kernel samples
@param[in] sigma standard deviation of the Gaussian
function
@param[in] n kernel size */
extern void SDT_gaussian1D(double *x, double sigma, int n);

/** @brief Computes earth gravity force.
Computes the earth gravity force acting on an object of a
given mass.
@param[in] mass Mass of the object (Kg)
@return Earth gravity force (N) */
extern double SDT_gravity(double mass);

/** @brief Applies a Hanning window to a chunk of samples.
Applies a Hanning window to a chunk of samples.
@param[in,out] sig samples to window
@param[in] n window size */
extern void SDT_hanning(double *sig, int n);

/** @brief Computes a direct Haar Wavelet Transform of the
incoming signal (in place).
@param[in,out] sig incoming signals
@param[in] n window size */
extern void SDT_haar(double *sig, long n);

/** @brief Computes an inverse Haar Wavelet Transform of
the incoming signal (in place).
@param[in,out] sig incoming signals
@param[in] n window size */
extern void SDT_ihaar(double *sig, long n);

/** @brief Returns a true value if SDT has been compiled in verbose mode */
extern int SDT_isVerbose();

/** @brief Checks if the selected value is the minimum
among its neighbors.
@param[in] x Array of data
@param[in] i Index of the selected value
@param[in] radius Number of neighbors to check, for each
direction
@return 1 if the selected value is less than its left
neighbors, and less than
or equal to its right neighbors. 0 otherwise */
extern int SDT_isHole(double *x, unsigned int i, unsigned int radius);

/** @brief Checks if the selected value is the maximum
among its neighbors.
@param[in] x Array of data
@param[in] i Index of the selected value
@param[in] radius Number of neighbors to check, for each
direction
@return 1 if the selected value is greater than its left
neighbors, and greater than or equal to its right
neighbors. 0 otherwise */
extern int SDT_isPeak(double *x, unsigned int i, unsigned int radius);

/** @brief Computes kinetic energy.
Computes the kinetic energy of an object, given its mass
and velocity.
@param[in] mass Mass of the object (Kg)
@param[in] velocity Velocity of the object (m/s)
@return Kinetic energy (J) */
extern double SDT_kinetic(double mass, double velocity);

/** @brief Returns the maximum value in an array of data.
@param[in] x Pointer to the data array
@param[in] n Length of the data array
@return Maximum value in the array */
extern double SDT_max(double *x, unsigned int n);

/** @brief Returns the minimum value in an array of data.
@param[in] x Pointer to the data array
@param[in] n Length of the data array
@return Minimum value in the array */
extern double SDT_min(double *x, unsigned int n);

/** @brief Returns the smallest power of 2 greater or equal
than u.
@param[in] u Input value
@return Smallest power of 2 greater or equal than u */
extern unsigned int SDT_nextPow2(unsigned int u);

/** @brief Rescales a value of known range into the
[0.0, 1.0] interval. Rescales a value of known range into
the [0.0, 1.0] interval.
@param[in] x Value to normalize
@param[in] min Lower bound
@param[in] max Upper bound
@return Value rescaled from [min, max] to [0.0, 1.0] */
extern double SDT_normalize(double x, double min, double max);

/** @brief Normalizes samples in a window so that their sum
is equal to 1.
@param[in,out] sig window to normalize
@param[in] n window size */
extern void SDT_normalizeWindow(double *sig, int n);

/** @brief Fills a buffer with ones.
Fills a buffer with ones.
@param[in,out] sig pointer to the buffer
@param[in] n buffer size */
extern void SDT_ones(double *sig, int n);

/** @brief Finds the kth smallest value in the input array.
Finds the kth smallest value in the input array.
@param[in] x input array
@param[in] n array size
@param[in] k item rank
@return kth smallest value in the array */
extern double SDT_rank(double *x, int n, int k);

/** @brief Removes the global average from samples in a
window.
@param[in,out] sig window to remove the average from
@param[in] n window size */
extern void SDT_removeDC(double *sig, int n);

/** @brief Finds regions of influence (local maxima and
minima) in a buffer. Finds regions of influence (local
maxima and minima) in a buffer.
@param[in] sig pointer to the buffer
@param[out] peaks indexes of the local maxima in the buffer
@param[out] bounds indexes of the local minima in the
buffer
@param[i] d samples have to be greater than d neighbors to
the left and to the right to be considered local maxima
@param[in] n buffer size */
extern int SDT_roi(double *sig, int *peaks, int *bounds, int d, int n);

/** @brief Time needed to travel the given distance at
Mach 1. Computes the amount of time, in samples, needed by
a sound wave propagating in air to travel a given distance.
Particularly useful to set the delay times of comb filters
and/or digital waveguides representing hollow cavities.
@param[in] length Distance (m)
@return Amount of samples to travel the distance at Mach 1
*/
extern double SDT_samplesInAir(double length);

/** @brief Inverse function for SDT_samplesInAir
@param[in] samples Amount of samples to travel the distance
at Mach 1
@return Distance (m) */
extern double SDT_samplesInAir_inv(double samples);

/** @brief Rescales a value from a source range to a target
range. Rescales a value from a source range to a target
range.
@param[in] x Value to rescale
@param[in] srcMin Lower bound of source value
@param[in] srcMax Upper bound of source value
@param[in] dstMin Lower bound of rescaled value
@param[in] dstMax Upper bound of rescaled value
@param[in] gamma Gamma factor
@return Value rescaled from [srcMin, srcMax] to [dstMin,
dstMax] with gamma factor \c gamma */
extern double SDT_scale(double x, double srcMin, double srcMax, double dstMin,
                        double dstMax, double gamma);

/** @brief Computes the signum function.
Computes the signum function.
@param[in] x Input value
@return Signum of x */
extern int SDT_signum(double x);

/** @brief Applies a sinc window (sin(2&pi;ft)/(2&pi;ft))
to a chunk of samples. Applies a sinc window
(sin(2&pi;ft)/(2&pi;ft)) to a chunk of samples.
@param[in,out] sig samples to window
@param[in] f digital frequency (cycles per sample)
@param[in] n window size */
extern void SDT_sinc(double *sig, double f, int n);

/** @brief Performs quadratic interpolation to estimate the
true position of a peak. Performs quadratic interpolation
to estimate the true position of a peak.
@param[in] sig signal buffer
@param[in] peak index of a local maximum
@return true peak position */
extern double SDT_truePeakPos(double *sig, int peak);

/** @brief Performs quadratic interpolation to estimate the
true amplitude value of a peak. Performs quadratic
interpolation to estimate the true amplitude value of a
peak.
@param[in] sig signal buffer
@param[in] peak index of a local maximum
@return true peak value */
extern double SDT_truePeakValue(double *sig, int peak);

/** @brief Returns the arithmetic mean of an array of
values weighted by the weights array
@param[in] values Pointer to the data array
@param[in] weights Pointer to the weights array
@param[in] n Length of the arrays
@return Arithmetic mean of the values array weighted by the
weights array */
extern double SDT_weightedAverage(double *values, double *weights,
                                  unsigned int n);

/** @brief Wraps a phase in the range -pi/pi.
Wraps a phase in the range -pi/pi.
@param[x] unwrapped phase
return wrapped phase */
extern double SDT_wrap(double x);

/** @brief Fills a buffer with zeros.
Fills a buffer with zeros.
@param[in,out] sig pointer to the buffer
@param[in] n buffer size */
extern void SDT_zeros(double *sig, int n);

#ifdef __cplusplus
};
#endif

#endif

/** @} */

#line 6 "src/SDTAnalysis.c"


/* Upstream source: src/SDTComplex.h */
#line 1 "src/SDTComplex.h"
/** @file SDTComplex.h
@defgroup complex SDTComplex.h: Handling complex numbers
This module contains data structures and functions to perform
basic operations with complex numbers.
@{ */

#ifndef SDT_COMPLEX_H
#define SDT_COMPLEX_H

#ifdef __cplusplus
extern "C" {
#endif

/** @brief Data structure containing the real and imaginary part of a complex
 * number. */
typedef struct SDTComplex {
  double r, i;
} SDTComplex;

/** @brief Returns a complex number with the given real and imaginary parts.
@param[in] real Real part
@param[in] imag Imaginary part
@return Complex number */
extern SDTComplex SDTComplex_car(double real, double imag);

/** @brief Returns a complex exponential with base e and given phase.
@param[in] phase Phase
@return Complex exponential */
extern SDTComplex SDTComplex_exp(double phase);

/** @brief Returns the absolute value (magnitude) of a complex number.
@param[in] a Input value
@return Absolute value of input */
extern double SDTComplex_abs(SDTComplex a);

/** @brief Returns the angle (phase) of a complex number.
@param[in] a Input value
@return Angle of input */
extern double SDTComplex_angle(SDTComplex a);

/** @brief Returns the complex conjugate of a complex number.
@param[in] a Input value
@return Complex conjugate of input */
extern SDTComplex SDTComplex_conj(SDTComplex a);

/** @brief Returns the sum of two complex numbers.
@param[in] a First operand
@param[in] b Second operand
@return a plus b */
extern SDTComplex SDTComplex_add(SDTComplex a, SDTComplex b);

/** @brief Returns the difference of two complex numbers.
@param[in] a First operand
@param[in] b Second operand
@return a minus b */
extern SDTComplex SDTComplex_sub(SDTComplex a, SDTComplex b);

/** @brief Returns the multiplication between two complex numbers.
@param[in] a First operand
@param[in] b Second operand
@return a times b */
extern SDTComplex SDTComplex_mult(SDTComplex a, SDTComplex b);

/** @brief Returns the division between two complex numbers.
@param[in] a First operand
@param[in] b Second operand
@return a divided by b */
extern SDTComplex SDTComplex_div(SDTComplex a, SDTComplex b);

/** @brief Returns the sum of a complex number and a real number.
@param[in] a Complex operand
@param[in] b Real operand
@return a plus b */
extern SDTComplex SDTComplex_addReal(SDTComplex a, double b);

/** @brief Returns the difference of a complex number and a real number.
@param[in] a Complex operand
@param[in] b Real operand
@return a minus b */
extern SDTComplex SDTComplex_subReal(SDTComplex a, double b);

/** @brief Returns the difference of a real number and a complex number.
@param[in] a Real operand
@param[in] b Complex operand
@return a minus b */
extern SDTComplex SDTComplex_realSub(double a, SDTComplex b);

/** @brief Returns the multiplication between a complex number and a real
number.
@param[in] a Complex operand
@param[in] b Real operand
@return a times b */
extern SDTComplex SDTComplex_multReal(SDTComplex a, double b);

/** @brief Returns the division between a complex number and a real number.
@param[in] a Complex operand
@param[in] b Real operand
@return a divided by b */
extern SDTComplex SDTComplex_divReal(SDTComplex a, double b);

/** @brief Returns the division between a real number and a complex number.
@param[in] a Real operand
@param[in] b Complex operand
@return a divided by b */
extern SDTComplex SDTComplex_realDiv(double a, SDTComplex b);

#ifdef __cplusplus
};
#endif

#endif

/** @} */

#line 7 "src/SDTAnalysis.c"


/* Upstream source: src/SDTFFT.h */
#line 1 "src/SDTFFT.h"

/* Already included: src/SDTComplex.h */

#line 1 "src/SDTFFT.h"


/** @file SDTFFT.h
@defgroup fft SDTFFT.h: Fast Fourier Transform
Data structures and functions to perform frequency analysis on signals
by means of the Discrete Fourier Transform and its inverse.
This implementation is based on the iterative version of the Cooley-Tukey
algorithm, works with double precision floating point arithmetic and provides an
optimization for the transformation of real-valued signals.
 
@{ */

#ifndef SDT_FFT_H
#define SDT_FFT_H

#ifdef __cplusplus
extern "C" {
#endif

/** @brief Opaque data structure, representing a FFT object. */
typedef struct SDTFFT SDTFFT;

/** @brief Object constructor.
@param[in] n FFT window length, must be a power of 2
@return Pointer to the newly created instance, or NULL if n is not a power of 2
*/
extern SDTFFT *SDTFFT_new(unsigned int n);

/** @brief Object destructor.
@param[in] Pointer to the instance to destroy */
extern void SDTFFT_free(SDTFFT *x);

/** @brief Performs a direct or inverse FFT of a complex-valued signal.
@param[in] inverse Perform a direct FFT if 0, or an inverse FFT otherwise
@param[in] in Input signal to transform, must be at least of length n
@param[out] out Transformed output, must be at least of length n. When
performing
an inverse transform, divide every sample by n to obtain the original signal */
extern void SDTFFT_fft(SDTFFT *x, int inverse, SDTComplex *in, SDTComplex *out);

/** @brief Performs a direct FFT of a real-valued signal.
@param[in] in Input signal to transform, must be at least of length 2n
@param[out] out Transformed output */
extern void SDTFFT_fftr(SDTFFT *x, double *in, SDTComplex *out);

/** @brief Performs an inverse FFT of a signal known to be real-valued.
@param[in] in Input FFT to invert
@param[out] out Reconstructed signal. Divide every sample by n
to obtain the original signal */
extern void SDTFFT_ifftr(SDTFFT *x, SDTComplex *in, double *out);

#ifdef __cplusplus
};
#endif

#endif

/** @} */
#line 8 "src/SDTAnalysis.c"


/* Upstream source: src/SDTFilters.h */
#line 1 "src/SDTFilters.h"

/* Already included: src/SDTCommonMacros.h */

#line 1 "src/SDTFilters.h"


/* Already included: src/SDTJSON.h */

#line 2 "src/SDTFilters.h"


/** @file SDTFilters.h
@defgroup filters SDTFilters.h: Audio filters
Various commonly used LTI systems:
filters, delay lines, circular buffers, waveguides and so on.
Extensively used in many other SDT modules.
@{ */

#ifndef SDT_FILTERS_H
#define SDT_FILTERS_H

#ifdef __cplusplus
extern "C" {
#endif

/** @defgroup onepole One pole filter
Simple one pole filter.
@{ */

/** @brief Opaque data structure for a one pole filter object. */
typedef struct SDTOnePole SDTOnePole;

/** @brief Object constructor.
@return Pointer to the new instance */
extern SDTOnePole *SDTOnePole_new();

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTOnePole_free(SDTOnePole *x);

/** @brief Manually sets the alpha coefficient
@param[in] f Weight of the input sample */
extern void SDTOnePole_setFeedback(SDTOnePole *x, double f);

/** @brief Puts the filter in lowpass mode, at the given cutoff frequency.
@param[in] f Cutoff frequency, in Hz */
extern void SDTOnePole_lowpass(SDTOnePole *x, double f);

/** @brief Puts the filter in highpass mode, at the given cutoff frequency.
@param[in] f Cutoff frequency, in Hz */
extern void SDTOnePole_highpass(SDTOnePole *x, double f);

/** @brief Signal processing routine.
Call this function at sample rate to compute the filtered signal.
@param[in] in Input sample
@return Output sample */
extern double SDTOnePole_dsp(SDTOnePole *x, double in);

/** @} */

/** @defgroup dcf DC Filter
One-pole one-zero filter intended for DC removal.
Gain is normalized to peak at 0dB.
@{ */

/** @brief Opaque data structure for a DC filter object. */
typedef struct SDTDCFilter SDTDCFilter;

/** @brief Object constructor.
@return Pointer to the new instance */
extern SDTDCFilter *SDTDCFilter_new();

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTDCFilter_free(SDTDCFilter *x);

/** @brief Sets the alpha coefficient
@param[in] f Feedback coefficient */
extern void SDTDCFilter_setFeedback(SDTDCFilter *x, double f);

/** @brief Sets the alpha coefficient so that the filter
has the desired -3dB cutoff frequency.

Call this function again when changing the sample rate
@param[in] f Cutoff frequency, in hertz */
extern void SDTDCFilter_setFrequency(SDTDCFilter *x, double f);

/** @brief Gets the alpha coefficient
@return Feedback coefficient */
extern double SDTDCFilter_getFeedback(const SDTDCFilter *x);

/** @brief Gets the -3dB cutoff frequency of the filter.
@return Cutoff frequency, in hertz */
extern double SDTDCFilter_getFrequency(const SDTDCFilter *x);

/** @brief Signal processing routine.
Call this function at sample rate to compute the filtered signal.
@param[in] in Input sample
@return Output sample */
extern double SDTDCFilter_dsp(SDTDCFilter *x, double in);

/** @} */

/** @defgroup allpass Allpass filter
Allpass filter, used to adjust phases in fractional delay lines.
@{ */

/** @brief Opaque data structure for an allpass filter object. */
typedef struct SDTAllPass SDTAllPass;

/** @brief Object constructor.
@return Pointer to the new instance */
extern SDTAllPass *SDTAllPass_new();

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTAllPass_free(SDTAllPass *x);

/** @brief Sets the feedback coefficient.
@param[in] f Weight of the input sample */
extern void SDTAllPass_setFeedback(SDTAllPass *x, double f);

/** @brief Signal processing routine.
Call this function at sample rate to compute the filtered signal.
@param[in] in Input sample
@return Output sample */
extern double SDTAllPass_dsp(SDTAllPass *x, double in);

/** @} */

/** @defgroup envelope Envelope follower
One pole envelope follower, with independent attack and release times.
@{ */

/** @brief Opaque data structure for an envelope tracker object. */
typedef struct SDTEnvelope SDTEnvelope;

/** @brief Object constructor.
@return Pointer to the new instance */
extern SDTEnvelope *SDTEnvelope_new();

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTEnvelope_free(SDTEnvelope *x);

/** @brief Deep-copies an envelope tracker.
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTEnvelope *SDTEnvelope_copy(SDTEnvelope *dest, const SDTEnvelope *src,
                                     unsigned char unsafe);

/** @brief Update inner filters. Manually call this function whenever you change
the SDT sample rate
@param[in] x Pointer to the instance to update */
extern void SDTEnvelope_update(SDTEnvelope *x);

/** @brief Registers an envelope tracker into the envelope trackers list with a
unique ID.
@param[in] x Envelope instance to register
@param[in] key Unique ID assigned to the envelope tracker instance
@return Zero on success, otherwise one */
extern int SDT_registerEnvelope(SDTEnvelope *x, const char *key);

/** @brief Queries the envelope trackers list by its unique ID.
If an envelope tracker with the ID is present, a pointer to the
envelope tracker is returned. Otherwise, a NULL pointer is
returned.
@param[in] key Unique ID assigned to the envelope tracker instance
@return Envelope instance pointer */
extern SDTEnvelope *SDT_getEnvelope(const char *key);

/** @brief Unregisters an envelope tracker from the envelope trackers list. If
an envelope tracker with the given ID is present, it is unregistered from the
list.
@param[in] key Unique ID of the envelope tracker instance to
unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterEnvelope(const char *key);

/** @brief Gets the attack time.
@return Attack time, in ms */
extern double SDTEnvelope_getAttack(const SDTEnvelope *x);

/** @brief Gets the release time.
@return Release time, in ms */
extern double SDTEnvelope_getRelease(const SDTEnvelope *x);

/** @brief Represent an envelope tracker as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTEnvelope_toJSON(const SDTEnvelope *x);

/** @brief Initialize an envelope tracker from a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern SDTEnvelope *SDTEnvelope_fromJSON(const json_value *x);

/** @brief Set parameters of an envelope tracker from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTEnvelope *SDTEnvelope_setParams(SDTEnvelope *x, const json_value *j,
                                          unsigned char unsafe);

/** @brief Sets the attack time.
@param[in] a Attack time, in ms */
extern void SDTEnvelope_setAttack(SDTEnvelope *x, double a);

/** @brief Sets the release time.
@param[in] r Release time, in ms */
extern void SDTEnvelope_setRelease(SDTEnvelope *x, double r);

/** @brief Signal processing routine.
Call this function at sample rate to compute the filtered signal.
@param[in] in Input sample
@return Output sample */
extern double SDTEnvelope_dsp(SDTEnvelope *x, double in);

/** @} */

/** @defgroup twopoles Two poles filter
Two poles filter, configurable as lowpass, highpass or resonant bandpass.
@{ */

/** @brief Opaque data structure for a two poles filter object. */
typedef struct SDTTwoPoles SDTTwoPoles;

/** @brief Object constructor.
@return Pointer to the new instance */
extern SDTTwoPoles *SDTTwoPoles_new();

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTTwoPoles_free(SDTTwoPoles *x);

/** @brief Puts the filter in lowpass mode, at the given cutoff frequency.
@param[in] fc Cutoff frequency, in Hz */
extern void SDTTwoPoles_lowpass(SDTTwoPoles *x, double fc);

/** @brief Puts the filter in highpass mode, at the given cutoff frequency.
@param[in] fc Cutoff frequency, in Hz */
extern void SDTTwoPoles_highpass(SDTTwoPoles *x, double fc);

/** @brief Puts the filter in resonant bandpass mode, at the given center
frequency and Q.
@param[in] fc Center frequency, in Hz
@param[in] q Q factor, in 1/octave */
extern void SDTTwoPoles_resonant(SDTTwoPoles *x, double fc, double q);

/** @brief Signal processing routine.
Call this function at sample rate to compute the filtered signal.
@param[in] in Input sample
@return Output sample */
extern double SDTTwoPoles_dsp(SDTTwoPoles *x, double in);

/** @} */

/** @defgroup biquad Cascade of biquadratic sections
Classic cascade of biquad sections, useful to implement a wide variety of
filters.
@{ */

/** @brief Opaque data structure for biquad cascade object. */
typedef struct SDTBiquad SDTBiquad;

/** @brief Object constructor.
@param[in] nSections Number of sections in the cascade.
The order of the resulting filter is twice this value (i.e. nSections = 4 ->
order = 8).
@return Pointer to the new instance */
extern SDTBiquad *SDTBiquad_new(int nSections);

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTBiquad_free(SDTBiquad *x);

#define SDT_BIQUAD Biquad
#define SDT_BIQUAD_NEW_ARGS 1
#define SDT_BIQUAD_ATTRIBUTES(T, A)

SDT_TYPE_COPY_H(SDT_BIQUAD)
SDT_DEFINE_HASHMAP_H(SDT_BIQUAD)
SDT_JSON_SERIALIZE_H(SDT_BIQUAD)
SDT_JSON_DESERIALIZE_H(SDT_BIQUAD)

/** @brief Designs a Butterworth lowpass filter, at the given cutoff frequency.
@param[in] fc Cutoff frequency, in Hz */
extern void SDTBiquad_butterworthLP(SDTBiquad *x, double fc);

/** @brief Designs a Butterworth highpass filter, at the given cutoff frequency.
@param[in] fc Cutoff frequency, in Hz */
extern void SDTBiquad_butterworthHP(SDTBiquad *x, double fc);

extern void SDTBiquad_butterworthAP(SDTBiquad *x, double fc);

/** @brief Designs the lowpass part of a Linkwitz-Riley crossover filter,
    at the given cutoff frequency.
    WARNING: the filter must have an even number of biquad sections!
@param[in] fc Cutoff frequency, in Hz */
extern void SDTBiquad_linkwitzRileyLP(SDTBiquad *x, double fc);

/** @brief Designs the highpass part of a Linkwitz-Riley crossover filter,
    at the given cutoff frequency.
    WARNING: the filter must have an even number of biquad sections!
@param[in] fc Cutoff frequency, in Hz */
extern void SDTBiquad_linkwitzRileyHP(SDTBiquad *x, double fc);

/** @brief Signal processing routine.
Call this function at sample rate to compute the filtered signal.
@param[in] in Input sample
@return Output sample */
extern double SDTBiquad_dsp(SDTBiquad *x, double in);

/** @} */

/** @defgroup average Moving average
Moving average filter, producing as output the average of the last input
samples.
@{ */

/** @brief Opaque data structure for a moving average filter object. */
typedef struct SDTAverage SDTAverage;

/** @brief Object constructor.
@param[in] size Moving average buffer size
@return Pointer to the new instance */
extern SDTAverage *SDTAverage_new(long size);

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTAverage_free(SDTAverage *x);

/** @brief Sets the averaging window.
@param[in] size Moving average window size [1,bufferSize] */
extern void SDTAverage_setWindow(SDTAverage *x, unsigned int i);

/** @brief Signal processing routine.
Call this function at sample rate to compute the filtered signal.
@param[in] in Input sample
@return Output sample */
extern double SDTAverage_dsp(SDTAverage *x, double in);

/** @} */

/** @defgroup delay Delay line
Delay line, supporting fractional and time-varying delay lengths.
@{ */

/** @brief Opaque data structure for a delay line object. */
typedef struct SDTDelay SDTDelay;

/** @brief Object constructor.
@param[in] maxDelay Buffer size, determining the maximum delay length, in
samples
@return Pointer to the new instance */
extern SDTDelay *SDTDelay_new(long maxDelay);

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTDelay_free(SDTDelay *x);

/** @brief Clears the buffer, therefore silencing the delayed signal. */
extern void SDTDelay_clear(SDTDelay *x);

extern long SDTDelay_getMaxDelay(const SDTDelay *x);
extern double SDTDelay_getDelay(const SDTDelay *x);

/** @brief Sets the delay time.
Fractional values are allowed. The delay time can be
continuously changed over time without audible glitches.
@param[in] f Delay time, in samples */
extern void SDTDelay_setDelay(SDTDelay *x, double f);

/** @brief Signal processing routine.
Call this function at sample rate to output the delayed signal.
@param[in] in Input sample
@return Output sample */
extern double SDTDelay_dsp(SDTDelay *x, double in);

/** @} */

/** @defgroup comb Comb filter
Comb filter, obtained adding to the input signal a rescaled and delayed copy of
itself. The filter works both in feed forward (delayed copy added to the output)
and feedback (delayed copy added to the input, causing a loop) configurations,
with independent gains and delay times.
@{ */

/** @brief Opaque data structure representing a comb filter object. */
typedef struct SDTComb SDTComb;

/** @brief Object constructor.
@param[in] maxXDelay Feed forward buffer size, in samples
@param[in] maxXDelay Feedback buffer size, in samples
@return Pointer to the new instance */
extern SDTComb *SDTComb_new(long maxXDelay, long maxYDelay);

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTComb_free(SDTComb *x);

extern long SDTComb_getMaxXDelay(const SDTComb *x);

extern long SDTComb_getMaxYDelay(const SDTComb *x);

/** @brief Sets the delay time for the feed forward section.
@param[in] f Feed forward delay time, in samples */
extern void SDTComb_setXDelay(SDTComb *x, double f);

/** @brief Sets the delay time for the feedback section.
@param[in] f Feedback delay time, in samples */
extern void SDTComb_setYDelay(SDTComb *x, double f);

/** @brief Sets the delay time for both sections.
@param[in] f Delay time, in samples */
extern void SDTComb_setXYDelay(SDTComb *x, double f);

/** @brief Sets the gain for the feed forward section.
@param[in] f Feed forward gain [0,1] */
extern void SDTComb_setXGain(SDTComb *x, double f);

/** @brief Sets the gain for the feedback section.
@param[in] f Feedback gain [0,1] */
extern void SDTComb_setYGain(SDTComb *x, double f);

/** @brief Sets the gain for both sections.
@param[in] f Gain [0,1] */
extern void SDTComb_setXYGain(SDTComb *x, double f);

/** @brief Signal processing routine.
Call this function at sample rate to output the filtered signal.
@param[in] in Input sample
@return Output sample */
extern double SDTComb_dsp(SDTComb *x, double in);

/** @} */

/** @defgroup waveguide Digital waveguide
Digital waveguide, simulating relection/refraction of waves in a medium
such as the air column in a tube or a vibrating string. Composed of two
delay lines of the same length, in a mutual feedback configuration.
@{ */

/** @brief Opaque data structure representing a digital waveguide object. */
typedef struct SDTWaveguide SDTWaveguide;

/** @brief Object constructor.
@param[in] maxDelay Size of the two buffers, in samples
@return Pointer to the new instance */
extern SDTWaveguide *SDTWaveguide_new(int maxDelay);

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTWaveguide_free(SDTWaveguide *x);

extern int SDTWaveguide_getMaxDelay(const SDTWaveguide *x);

extern double SDTWaveguide_getDelay(const SDTWaveguide *x);

extern double SDTWaveguide_getFwdFeedback(const SDTWaveguide *x);

extern double SDTWaveguide_getRevFeedback(const SDTWaveguide *x);

/** @brief Reads the output signal coming from the right side of the waveguide.
@return Output sample */
extern double SDTWaveguide_getFwdOut(SDTWaveguide *x);

/** @brief Reads the output signal coming from the left side of the waveguide.
@return Output sample */
extern double SDTWaveguide_getRevOut(SDTWaveguide *x);

/** @brief Sets the length of the waveguide, in samples.
@param[in] f Delay time, in samples */
extern void SDTWaveguide_setDelay(SDTWaveguide *x, double f);

/** @brief Sets the feedback on the right side.
Determines how much energy gets fed back into the system
after the wave reaches the right side of the waveguide.
Consequently, this value also determines how much attenuated
is the output on the same side.
@param[in] f Feedback gain [0,1] */
extern void SDTWaveguide_setFwdFeedback(SDTWaveguide *x, double f);

/** @brief Sets the feedback on the left side.
Determines how much energy gets fed back into the system
after the wave reaches the left side of the waveguide.
Consequently, this value also determines how much attenuated
is the output on the same side.
@param[in] f Feedback gain [0,1] */
extern void SDTWaveguide_setRevFeedback(SDTWaveguide *x, double f);

/** @brief Sets the frequency damping on the right side.
@param[in] f High frequency damping [0,1] */
extern void SDTWaveguide_setFwdDamping(SDTWaveguide *x, double f);

/** @brief Sets the frequency damping on the left side.
@param[in] f High frequency damping [0,1] */
extern void SDTWaveguide_setRevDamping(SDTWaveguide *x, double f);

/** @brief Signal processing routine.
Call this function at sample rate to compute the output samples.
To read them, call the respective functions
SDTWaveguide_getFwdOut() and SDTWaveguide_getRevOut().
@param[in] fwdIn Input coming from the left side of the waveguide
@param[in] fwdIn Input coming from the right side of the waveguide */
extern void SDTWaveguide_dsp(SDTWaveguide *x, double fwdIn, double revIn);

/** @} */

#ifdef __cplusplus
};
#endif

#endif

/** @} */
#line 9 "src/SDTAnalysis.c"


/* Upstream source: src/SDTStructs.h */
#line 1 "src/SDTStructs.h"
/** @file SDTStructs.h
@defgroup structs SDTStructs.h: Common data structures
@{ */

#ifndef SDT_STRUCTS_H
#define SDT_STRUCTS_H

#ifdef __cplusplus
extern "C" {
#endif

/** @brief Opaque data structure for a hashmap object */
typedef struct SDTHashmap SDTHashmap;

/** @brief Object constructor.
@param[in] size Number of bins in the hashmap
@return Pointer to the new instance */
extern SDTHashmap *SDTHashmap_new(int size);

/** @brief Object destructor.
@param[in] x pointer to the instance to destroy */
extern void SDTHashmap_free(SDTHashmap *x);

/** @brief Looks for an entry with the given key in the hashmap.
@param[in] key Key to look for in the hashmap
@return Value associated to the key if found, NULL otherwise */
extern void *SDTHashmap_get(SDTHashmap *x, const char *key);

/** @brief Inserts a key/value pair in the hashmap.
@param[in] key Key to associate to the value
@param[in] value Value to insert in the hashmap
@return 0 if insertion is successful, 1 otherwise (e.g. key already present) */
extern int SDTHashmap_put(SDTHashmap *x, const char *key, void *value);

/** @brief Deletes a key/value pair from the hashmap.
@param[in] key Key to look for in the hashmap
@return 0 if deletion is successful, 1 otherwise (e.g. key not found) */
extern int SDTHashmap_del(SDTHashmap *x, const char *key);

/** @brief Deletes all the entries in the hashmap. */
extern void SDTHashmap_clear(SDTHashmap *x);

/** @brief Returns 1 if the hashmap is empty, otherwise 0. */
extern int SDTHashmap_empty(const SDTHashmap *x);

/** --- Macros ------------------------------------------------------------- */
#define SDT_HASHMAP_SIZE_DEFAULT 59

#define _SDT_HASHMAP_FUNCTIONS(TYPENAME)                                       \
  static SDTHashmap *hashmap_##TYPENAME = NULL;                                \
  int SDT_register##TYPENAME(SDT##TYPENAME *x, const char *key) {              \
    if (!hashmap_##TYPENAME)                                                   \
      hashmap_##TYPENAME = SDTHashmap_new(SDT_HASHMAP_SIZE_DEFAULT);           \
    if (SDTHashmap_put(hashmap_##TYPENAME, key, x)) {                          \
      SDT_LOGA(WARN, "Not registering. Key already present: %s\n", key);       \
      return 1;                                                                \
    }                                                                          \
    return 0;                                                                  \
  }                                                                            \
  SDT##TYPENAME *SDT_get##TYPENAME(const char *key) {                          \
    return (hashmap_##TYPENAME) ? SDTHashmap_get(hashmap_##TYPENAME, key) : 0; \
  }                                                                            \
  int SDT_unregister##TYPENAME(const char *key) {                              \
    if (!hashmap_##TYPENAME) return 1;                                         \
    if (SDTHashmap_del(hashmap_##TYPENAME, key)) return 1;                     \
    if (SDTHashmap_empty(hashmap_##TYPENAME)) {                                \
      SDT_LOGA(DEBUG, "Deleting hashmap (was emptied): %p\n",                  \
               hashmap_##TYPENAME);                                            \
      SDTHashmap_free(hashmap_##TYPENAME);                                     \
      hashmap_##TYPENAME = NULL;                                               \
    }                                                                          \
    return 0;                                                                  \
  }

#define _SDT_COPY_FUNCTION(TYPENAME)                                         \
  SDT##TYPENAME *SDT##TYPENAME##_copy(                                       \
      SDT##TYPENAME *dest, const SDT##TYPENAME *src, unsigned char unsafe) { \
    json_value *j = SDT##TYPENAME##_toJSON(src);                             \
    SDT##TYPENAME##_setParams(dest, j, unsafe);                              \
    json_builder_free(j);                                                    \
    return dest;                                                             \
  }

// Call this macro like this:
//   _SDT_TYPE_UPDATE_##U(T, O);
// If U is empty, then the macro will expand to nothing
#define _SDT_TYPE_UPDATE_(T, O)
// If U is update, then the macro will expand to call the update function
// of type T on the object O
#define _SDT_TYPE_UPDATE_update(T, O) SDT##T##_update(O)

/** ------------------------------------------------------------------------ */

#ifdef __cplusplus
};
#endif

#endif

/** @} */

#line 10 "src/SDTAnalysis.c"


#define MYO_SR 1000
#define MYO_SS 100

struct SDTZeroCrossing {
  double *in, *win;
  int i, j, size, skip;
};

SDTZeroCrossing *SDTZeroCrossing_new(unsigned int size) {
  SDTZeroCrossing *x;
  if (!size) size = SDT_ZEROCROSSING_SIZE_DEFAULT;

  x = (SDTZeroCrossing *)malloc(sizeof(SDTZeroCrossing));
  x->in = (double *)malloc(2 * size * sizeof(double));
  SDT_zeros(x->in, 2 * size);
  x->win = (double *)malloc(size * sizeof(double));
  SDT_zeros(x->win, size);
  x->i = 0;
  x->j = 0;
  x->size = size;
  x->skip = size;
  return x;
}

void SDTZeroCrossing_free(SDTZeroCrossing *x) {
  free(x->in);
  free(x->win);
  free(x);
}

void SDTZeroCrossing_setSize(SDTZeroCrossing *x, unsigned int f) {
  free(x->in);
  free(x->win);

  x->in = (double *)malloc(2 * f * sizeof(double));
  SDT_zeros(x->in, 2 * f);
  x->win = (double *)malloc(f * sizeof(double));
  SDT_zeros(x->win, f);
  x->i = 0;
  x->j = 0;
  x->skip = f * x->skip / x->size;
  x->size = f;
}

_SDT_COPY_FUNCTION(ZeroCrossing)

_SDT_HASHMAP_FUNCTIONS(ZeroCrossing)

json_value *SDTZeroCrossing_toJSON(const SDTZeroCrossing *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "size", json_integer_new(SDTZeroCrossing_getSize(x)));
  json_object_push(obj, "overlap",
                   json_double_new(SDTZeroCrossing_getOverlap(x)));
  return obj;
}

SDTZeroCrossing *SDTZeroCrossing_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;

  unsigned int size = SDT_ZEROCROSSING_SIZE_DEFAULT;
  _SDT_GET_PARAM_FROM_JSON(size, x, size, integer);

  SDTZeroCrossing *y = SDTZeroCrossing_new(size);
  return SDTZeroCrossing_setParams(y, x, 0);
}

SDTZeroCrossing *SDTZeroCrossing_setParams(SDTZeroCrossing *x,
                                           const json_value *j,
                                           unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;
  _SDT_SET_UNSAFE_PARAM_FROM_JSON(ZeroCrossing, x, j, Size, size, integer,
                                  unsafe);
  _SDT_SET_DOUBLE_FROM_JSON(ZeroCrossing, x, j, Overlap, overlap);

  return x;
}

unsigned int SDTZeroCrossing_getSize(const SDTZeroCrossing *x) {
  return x->size;
}

double SDTZeroCrossing_getOverlap(const SDTZeroCrossing *x) {
  return 1 - ((double)x->skip) / x->size;
}

void SDTZeroCrossing_setOverlap(SDTZeroCrossing *x, double f) {
  x->skip = SDT_clip((1.0 - f) * x->size, 1, x->size);
}

int SDTZeroCrossing_dsp(SDTZeroCrossing *x, double *out, double in) {
  int i, zerox;
  x->in[x->i] = in;
  x->in[x->size + x->i] = x->in[x->i];
  x->i = (x->i + 1) % x->size;
  x->j = (x->j + 1) % x->skip;
  if (x->j) return 0;
  zerox = 0;
  x->win[0] = x->in[x->i];
  for (i = 1; i < x->size; i++) {
    x->win[i] = x->in[x->i + i];
    zerox += (x->win[i - 1] >= 0.0 && x->win[i] < 0.0) ||
             (x->win[i - 1] <= 0.0 && x->win[i] > 0.0);
  }
  out[0] = (double)zerox / (double)x->size;
  return 1;
}

//-------------------------------------------------------------------------------------//

struct SDTMyoelastic {
  SDTTwoPoles *inRMS, *impRMS, *myoRMS, *restRMS;
  SDTBiquad *dcHP, *lowLP, *lowHP, *highLP, *highHP;
  double dcCut, lowCut, highCut, threshold, imp, myo, impAct, myoAct, impFreq,
      myoFreq;
  int impCount, myoCount;
};

SDTMyoelastic *SDTMyoelastic_new() {
  SDTMyoelastic *x;
  // int i;

  x = (SDTMyoelastic *)malloc(sizeof(SDTMyoelastic));
  x->inRMS = SDTTwoPoles_new();
  x->impRMS = SDTTwoPoles_new();
  x->myoRMS = SDTTwoPoles_new();
  x->restRMS = SDTTwoPoles_new();
  x->dcHP = SDTBiquad_new(4);
  x->lowLP = SDTBiquad_new(4);
  x->lowHP = SDTBiquad_new(4);
  x->highLP = SDTBiquad_new(4);
  x->highHP = SDTBiquad_new(4);
  x->dcCut = 1.0;
  x->lowCut = 1.0;
  x->highCut = 1.0;
  x->threshold = 0.0;
  x->imp = 0.0;
  x->myo = 0.0;
  x->impAct = 0.0;
  x->myoAct = 0.0;
  x->impFreq = 0.0;
  x->myoFreq = 0.0;
  x->impCount = 0;
  x->myoCount = 0;
  return x;
}

void SDTMyoelastic_free(SDTMyoelastic *x) {
  SDTTwoPoles_free(x->inRMS);
  SDTTwoPoles_free(x->impRMS);
  SDTTwoPoles_free(x->myoRMS);
  SDTTwoPoles_free(x->restRMS);
  SDTBiquad_free(x->dcHP);
  SDTBiquad_free(x->lowLP);
  SDTBiquad_free(x->lowHP);
  SDTBiquad_free(x->highLP);
  SDTBiquad_free(x->highHP);
  free(x);
}

_SDT_COPY_FUNCTION(Myoelastic)

_SDT_HASHMAP_FUNCTIONS(Myoelastic)

double SDTMyoelastic_getDcFrequency(const SDTMyoelastic *x) { return x->dcCut; }

double SDTMyoelastic_getLowFrequency(const SDTMyoelastic *x) {
  return x->lowCut;
}

double SDTMyoelastic_getHighFrequency(const SDTMyoelastic *x) {
  return x->highCut;
}

double SDTMyoelastic_getThreshold(const SDTMyoelastic *x) {
  return x->threshold;
}

json_value *SDTMyoelastic_toJSON(const SDTMyoelastic *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "dcFrequency",
                   json_double_new(SDTMyoelastic_getDcFrequency(x)));
  json_object_push(obj, "lowFrequency",
                   json_double_new(SDTMyoelastic_getLowFrequency(x)));
  json_object_push(obj, "highFrequency",
                   json_double_new(SDTMyoelastic_getHighFrequency(x)));
  json_object_push(obj, "threshold",
                   json_double_new(SDTMyoelastic_getThreshold(x)));
  return obj;
}

SDTMyoelastic *SDTMyoelastic_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;
  SDTMyoelastic *y = SDTMyoelastic_new();
  return SDTMyoelastic_setParams(y, x, 0);
}

SDTMyoelastic *SDTMyoelastic_setParams(SDTMyoelastic *x, const json_value *j,
                                       unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_DOUBLE_FROM_JSON(Myoelastic, x, j, DcFrequency, dcFrequency);
  _SDT_SET_DOUBLE_FROM_JSON(Myoelastic, x, j, LowFrequency, lowFrequency);
  _SDT_SET_DOUBLE_FROM_JSON(Myoelastic, x, j, HighFrequency, highFrequency);
  _SDT_SET_DOUBLE_FROM_JSON(Myoelastic, x, j, Threshold, threshold);

  return x;
}

void SDTMyoelastic_update(SDTMyoelastic *x) {
  SDTTwoPoles_lowpass(x->inRMS, 1000.0);
  SDTTwoPoles_lowpass(x->impRMS, x->dcCut);
  SDTTwoPoles_lowpass(x->myoRMS, x->dcCut);
  SDTTwoPoles_lowpass(x->restRMS, x->dcCut);
  SDTBiquad_linkwitzRileyHP(x->dcHP, x->dcCut);
  SDTBiquad_linkwitzRileyLP(x->lowLP, x->lowCut);
  SDTBiquad_linkwitzRileyHP(x->lowHP, x->lowCut);
  SDTBiquad_linkwitzRileyLP(x->highLP, x->highCut);
  SDTBiquad_linkwitzRileyHP(x->highHP, x->highCut);
}

void SDTMyoelastic_setDcFrequency(SDTMyoelastic *x, double f) {
  x->dcCut = fmax(f, 1.0);
}

void SDTMyoelastic_setLowFrequency(SDTMyoelastic *x, double f) {
  x->lowCut = fmax(f, 1.0);
}

void SDTMyoelastic_setHighFrequency(SDTMyoelastic *x, double f) {
  x->highCut = fmax(f, 1.0);
}

void SDTMyoelastic_setThreshold(SDTMyoelastic *x, double f) {
  x->threshold = f;
}

int SDTMyoelastic_dsp(SDTMyoelastic *x, double *outs, double in) {
  double rms, imp, myo, rest, impRMS, myoRMS, restRMS, totRMS;

  rms = sqrt(SDTTwoPoles_dsp(x->inRMS, in * in));
  imp = SDTBiquad_dsp(x->dcHP, rms);
  imp = SDTBiquad_dsp(x->lowLP, imp);
  myo = SDTBiquad_dsp(x->lowHP, rms);
  myo = SDTBiquad_dsp(x->highLP, myo);
  rest = SDTBiquad_dsp(x->highHP, rms);
  impRMS = sqrt(SDTTwoPoles_dsp(x->impRMS, imp * imp));
  myoRMS = sqrt(SDTTwoPoles_dsp(x->myoRMS, myo * myo));
  restRMS = sqrt(SDTTwoPoles_dsp(x->restRMS, rest * rest));
  totRMS = impRMS + myoRMS + restRMS;
  x->impCount += 1;
  x->myoCount += 1;
  x->impAct = impRMS / totRMS;
  if (x->imp < 0 && imp >= 0) {
    x->impFreq = SDT_sampleRate / x->impCount;
    x->impCount = 0;
  }
  x->myoAct = myoRMS / totRMS;
  if (x->myo < 0 && myo >= 0) {
    x->myoFreq = SDT_sampleRate / x->myoCount;
    x->myoCount = 0;
  }
  x->imp = imp;
  x->myo = myo;
  if (totRMS > x->threshold) {
    outs[0] = x->impAct;
    outs[1] = x->impFreq;
    outs[2] = x->myoAct;
    outs[3] = x->myoFreq;
  } else {
    outs[0] = 0.0;
    outs[1] = 0.0;
    outs[2] = 0.0;
    outs[3] = 0.0;
  }
  return 1;
}

//-------------------------------------------------------------------------------------//

struct SDTSpectralFeats {
  double *in, *win, *currMag, *prevMag, magnitude, centroid, spread, skewness,
      kurtosis, flatness, flux, onset, min, max;
  SDTComplex *fft;
  SDTFFT *fftPlan;
  int i, j, size, fftSize, skip;
};

SDTSpectralFeats *SDTSpectralFeats_new(unsigned int size) {
  if (!size) size = SDT_SPECTRALFEATS_SIZE_DEFAULT;
  SDTSpectralFeats *x;
  int i, fftSize;

  fftSize = size / 2 + 1;
  x = (SDTSpectralFeats *)malloc(sizeof(SDTSpectralFeats));
  x->in = (double *)malloc(2 * size * sizeof(double));
  x->win = (double *)malloc(size * sizeof(double));
  x->fft = (SDTComplex *)malloc(fftSize * sizeof(SDTComplex));
  x->currMag = (double *)malloc(fftSize * sizeof(double));
  x->prevMag = (double *)malloc(fftSize * sizeof(double));
  for (i = 0; i < size; i++) {
    x->in[i] = 0.0;
    x->in[size + i] = 0.0;
    x->win[i] = 0.0;
  }
  for (i = 0; i < fftSize; i++) {
    x->fft[i] = SDTComplex_car(0.0, 0.0);
    x->currMag[i] = 0.0;
    x->prevMag[i] = 0.0;
  }
  x->centroid = 0.0;
  x->spread = 0.0;
  x->skewness = 0.0;
  x->kurtosis = 0.0;
  x->flatness = 0.0;
  x->flux = 0.0;
  x->onset = 0.0;
  x->fftPlan = SDTFFT_new(size / 2);
  x->i = 0;
  x->j = 0;
  x->size = size;
  x->fftSize = fftSize;
  x->skip = size;
  x->min = 0.0;
  x->max = -1.0;
  return x;
}

void SDTSpectralFeats_free(SDTSpectralFeats *x) {
  free(x->in);
  free(x->win);
  free(x->fft);
  free(x->currMag);
  free(x->prevMag);
  SDTFFT_free(x->fftPlan);
  free(x);
}

_SDT_COPY_FUNCTION(SpectralFeats)

_SDT_HASHMAP_FUNCTIONS(SpectralFeats)

SDTSpectralFeats *SDTSpectralFeats_setParams(SDTSpectralFeats *x,
                                             const json_value *j,
                                             unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_UNSAFE_PARAM_FROM_JSON(SpectralFeats, x, j, Size, size, integer,
                                  unsafe);

  _SDT_SET_DOUBLE_FROM_JSON(SpectralFeats, x, j, Overlap, overlap);
  _SDT_SET_DOUBLE_FROM_JSON(SpectralFeats, x, j, MinFreq, minFreq);
  _SDT_SET_DOUBLE_FROM_JSON(SpectralFeats, x, j, MaxFreq, maxFreq);

  return x;
}

json_value *SDTSpectralFeats_toJSON(const SDTSpectralFeats *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "size", json_integer_new(SDTSpectralFeats_getSize(x)));
  json_object_push(obj, "overlap",
                   json_double_new(SDTSpectralFeats_getOverlap(x)));
  json_object_push(obj, "minFreq",
                   json_double_new(SDTSpectralFeats_getMinFreq(x)));
  json_object_push(obj, "maxFreq",
                   json_double_new(SDTSpectralFeats_getMaxFreq(x)));
  return obj;
}

SDTSpectralFeats *SDTSpectralFeats_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;

  unsigned int size = SDT_SPECTRALFEATS_SIZE_DEFAULT;
  _SDT_GET_PARAM_FROM_JSON(size, x, size, integer);

  SDTSpectralFeats *y = SDTSpectralFeats_new(size);
  return SDTSpectralFeats_setParams(y, x, 0);
}

void SDTSpectralFeats_setSize(SDTSpectralFeats *x, unsigned int f) {
  free(x->in);
  free(x->win);
  free(x->fft);
  free(x->currMag);
  free(x->prevMag);

  x->in = calloc(2 * f, sizeof(double));
  x->win = calloc(f, sizeof(double));
  int fftSize = f / 2 + 1;
  x->currMag = calloc(fftSize, sizeof(double));
  x->prevMag = calloc(fftSize, sizeof(double));

  x->fft = (SDTComplex *)malloc(fftSize * sizeof(SDTComplex));
  for (unsigned int i = 0; i < fftSize; i++)
    x->fft[i] = SDTComplex_car(0.0, 0.0);

  SDTFFT_free(x->fftPlan);
  x->fftPlan = SDTFFT_new(f / 2);
  x->i = 0;
  x->j = 0;
  x->fftSize = fftSize;
  x->skip = f * x->skip / x->size;
  x->size = f;
}

unsigned int SDTSpectralFeats_getSize(const SDTSpectralFeats *x) {
  return x->size;
}

double SDTSpectralFeats_getOverlap(const SDTSpectralFeats *x) {
  return 1 - ((double)x->skip) / x->size;
}

double SDTSpectralFeats_getMinFreq(const SDTSpectralFeats *x) { return x->min; }

double SDTSpectralFeats_getMaxFreq(const SDTSpectralFeats *x) { return x->max; }

void SDTSpectralFeats_setOverlap(SDTSpectralFeats *x, double f) {
  x->skip = SDT_clip((1.0 - f) * x->size, 1, x->size);
}

void SDTSpectralFeats_setMinFreq(SDTSpectralFeats *x, double f) {
  x->min = (f > 0) ? f : 0.0;
}

void SDTSpectralFeats_setMaxFreq(SDTSpectralFeats *x, double f) { x->max = f; }

int SDTSpectralFeats_dsp(SDTSpectralFeats *x, double *outs, double in) {
  double *swap, sum, logSum, binSum, dev, deltaMag;
  int i, i_min, i_max, i_delta;

  i_min = (int)floor(x->min * x->size * SDT_timeStep);
  if (x->max < 0) {
    i_max = x->size;
  } else {
    i_max = (int)ceil(x->max * x->size * SDT_timeStep);
    if (i_max > x->size) i_max = x->size;
  }
  i_delta = i_max - i_min;
  if (!i_delta) i_delta = 1;

  x->in[x->i] = in;
  x->in[x->size + x->i] = in;
  x->i = (x->i + 1) % x->size;
  x->j = (x->j + 1) % x->skip;
  if (x->j) return 0;
  x->magnitude = 0.0;
  x->centroid = 0.0;
  x->spread = 0.0;
  x->skewness = 0.0;
  x->kurtosis = 0.0;
  x->flatness = 0.0;
  x->flux = 0.0;
  x->onset = 0.0;
  swap = x->prevMag;
  x->prevMag = x->currMag;
  x->currMag = swap;
  for (i = 0; i < x->size; i++) {
    x->win[i] = 2 * x->in[x->i + i];
  }
  SDT_hanning(x->win, x->size);
  SDTFFT_fftr(x->fftPlan, x->win, x->fft);
  sum = 0.0;
  logSum = 0.0;
  binSum = 0.0;
  for (i = i_min; i < i_max; i++) {
    x->currMag[i] = SDTComplex_abs(x->fft[i]);
    sum += x->currMag[i];
    logSum += log(x->currMag[i]);
    binSum += x->currMag[i] * (i - i_min + 0.5);
  }
  x->magnitude = sum / i_delta;
  x->flatness = exp(logSum / i_delta) / x->magnitude;
  x->centroid = binSum / (sum * i_delta);
  for (i = i_min; i < i_max; i++) {
    dev = (i - i_min + 0.5) / i_delta - x->centroid;
    x->spread += pow(dev, 2) * x->currMag[i];
    x->skewness += pow(dev, 3) * x->currMag[i];
    x->kurtosis += pow(dev, 4) * x->currMag[i];
    deltaMag = x->currMag[i] - x->prevMag[i];
    x->flux += deltaMag * deltaMag;
    if (deltaMag > 0.0) x->onset += deltaMag;
  }
  x->spread = sqrt(x->spread / sum);
  x->skewness = x->skewness / (pow(x->spread, 3.0) * sum);
  x->kurtosis = x->kurtosis / (pow(x->spread, 4.0) * sum) - 3.0;
  x->flux = sqrt(x->flux / i_delta);
  x->onset /= i_delta;
  outs[0] = isnormal(x->magnitude) ? x->magnitude : 0;
  outs[1] = isnormal(x->centroid) ? x->centroid : 0;
  outs[2] = isnormal(x->spread) ? x->spread : 0;
  outs[3] = isnormal(x->skewness) ? x->skewness : 0;
  outs[4] = isnormal(x->kurtosis) ? x->kurtosis : 0;
  outs[5] = isnormal(x->flatness) ? x->flatness : 0;
  outs[6] = isnormal(x->flux) ? x->flux : 0;
  outs[7] = isnormal(x->onset) ? x->onset : 0;
  return 1;
}

//-------------------------------------------------------------------------------------//

struct SDTPitch {
  double *in, *win, *acf, *nsdf, tol, pitch, clarity;
  SDTComplex *fft;
  SDTFFT *fftPlan;
  int curr, count, size, skip, seek;
};

SDTPitch *SDTPitch_new(unsigned int size) {
  SDTPitch *x;
  int i;

  x = (SDTPitch *)malloc(sizeof(SDTPitch));
  x->in = (double *)malloc(2 * size * sizeof(double));
  x->win = (double *)malloc(2 * size * sizeof(double));
  x->fft = (SDTComplex *)malloc((size + 1) * sizeof(SDTComplex));
  x->acf = (double *)malloc(2 * size * sizeof(double));
  x->nsdf = (double *)malloc(size * sizeof(double));
  for (i = 0; i < size; i++) {
    x->in[i] = 0.0;
    x->in[size + i] = 0.0;
    x->win[i] = 0.0;
    x->win[size + i] = 0.0;
    x->fft[i] = SDTComplex_car(0.0, 0.0);
    x->acf[i] = 0.0;
    x->acf[size + i] = 0.0;
    x->nsdf[i] = 0.0;
  }
  x->fft[size] = SDTComplex_car(0.0, 0.0);
  x->tol = 0.2;
  x->pitch = 0.0;
  x->clarity = 0.0;
  x->fftPlan = SDTFFT_new(size);
  x->curr = 0;
  x->count = 0;
  x->size = size;
  x->skip = size;
  x->seek = 0.85 * x->size;
  return x;
}

void SDTPitch_free(SDTPitch *x) {
  free(x->in);
  free(x->win);
  free(x->fft);
  free(x->acf);
  free(x->nsdf);
  SDTFFT_free(x->fftPlan);
  free(x);
}

void SDTPitch_setSize(SDTPitch *x, unsigned int f) {
  free(x->in);
  free(x->win);
  free(x->acf);
  free(x->nsdf);
  free(x->fft);

  x->in = calloc(2 * f, sizeof(double));
  x->win = calloc(2 * f, sizeof(double));
  x->acf = calloc(2 * f, sizeof(double));
  x->nsdf = calloc(f, sizeof(double));

  x->fft = (SDTComplex *)malloc((f + 1) * sizeof(SDTComplex));
  for (unsigned int i = 0; i <= f; i++) x->fft[i] = SDTComplex_car(0.0, 0.0);

  SDTFFT_free(x->fftPlan);
  x->fftPlan = SDTFFT_new(f);
  x->curr = 0;
  x->count = 0;
  x->skip = f * x->skip / x->size;
  x->seek = 0.85 * f;
  x->size = f;
}

_SDT_COPY_FUNCTION(Pitch)

_SDT_HASHMAP_FUNCTIONS(Pitch)

json_value *SDTPitch_toJSON(const SDTPitch *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "size", json_integer_new(SDTPitch_getSize(x)));
  json_object_push(obj, "overlap", json_double_new(SDTPitch_getOverlap(x)));
  json_object_push(obj, "tolerance", json_double_new(SDTPitch_getTolerance(x)));
  return obj;
}

SDTPitch *SDTPitch_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;

  unsigned int size = SDT_PITCH_SIZE_DEFAULT;
  _SDT_GET_PARAM_FROM_JSON(size, x, size, integer);

  SDTPitch *y = SDTPitch_new(size);
  return SDTPitch_setParams(y, x, 0);
}

SDTPitch *SDTPitch_setParams(SDTPitch *x, const json_value *j,
                             unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_UNSAFE_PARAM_FROM_JSON(Pitch, x, j, Size, size, integer, unsafe);

  _SDT_SET_DOUBLE_FROM_JSON(Pitch, x, j, Overlap, overlap);
  _SDT_SET_DOUBLE_FROM_JSON(Pitch, x, j, Tolerance, tolerance);

  return x;
}

unsigned int SDTPitch_getSize(const SDTPitch *x) { return x->size; }

double SDTPitch_getOverlap(const SDTPitch *x) {
  return 1 - ((double)x->skip) / x->size;
}

double SDTPitch_getTolerance(const SDTPitch *x) { return x->tol; }

void SDTPitch_setOverlap(SDTPitch *x, double f) {
  x->skip = SDT_clip((1.0 - f) * x->size, 1, x->size);
}

void SDTPitch_setTolerance(SDTPitch *x, double f) {
  x->tol = SDT_fclip(f, 0.0, 1.0);
}

int SDTPitch_dsp(SDTPitch *x, double *outs, double in) {
  double a, b, c, norm, rebias, peakValue, biasValue, maxValue;
  int i, j;

  x->in[x->curr] = in;
  x->in[x->curr + x->size] = in;
  x->curr = (x->curr + 1) % x->size;
  x->count = (x->count + 1) % x->skip;
  if (x->count != 0) return 0;
  for (i = 0; i < x->size; i++) {
    x->win[i] = x->in[x->curr + i];
  }
  x->win[0] = 1.0;
  SDTFFT_fftr(x->fftPlan, x->win, x->fft);
  for (i = 0; i <= x->size; i++) {
    x->fft[i] = SDTComplex_mult(x->fft[i], SDTComplex_conj(x->fft[i]));
  }
  SDTFFT_ifftr(x->fftPlan, x->fft, x->acf);
  norm = x->acf[0];
  for (i = 0; i < x->seek; i++) {
    j = x->size - i - 1;
    x->nsdf[i] = x->acf[i] / norm;
    norm -= (x->win[i] * x->win[i] + x->win[j] * x->win[j]) * x->size;
  }
  for (i = 1; i < x->seek; i++) {
    if (x->nsdf[i] < 0) break;
  }
  x->pitch = 0.0;
  x->clarity = 0.0;
  maxValue = 0.0;
  for (; i < x->seek - 1; i++) {
    if (x->nsdf[i - 1] < x->nsdf[i] && x->nsdf[i] > x->nsdf[i + 1]) {
      a = x->nsdf[i - 1];
      b = x->nsdf[i];
      c = x->nsdf[i + 1];
      rebias = 1.0 - (i * x->tol) / x->seek;
      peakValue = b + 0.5 * (0.5 * ((c - a) * (c - a))) / (2 * b - a - c);
      biasValue = rebias * peakValue;
      if (biasValue > maxValue) {
        x->pitch = SDT_sampleRate / (i + (0.5 * (c - a)) / (2 * b - a - c));
        x->clarity = peakValue;
        maxValue = biasValue;
      }
    }
  }
  outs[0] = x->pitch;
  outs[1] = x->clarity;
  return 1;
}

/* Upstream source: src/SDTCommon.c */
#line 1 "src/SDTCommon.c"

/* Already included: src/SDTCommon.h */

#line 1 "src/SDTCommon.c"


#include <assert.h>
#include <limits.h>
#include <math.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

double SDT_sampleRate = 0.0;
double SDT_timeStep = 0.0;

void SDT_setSampleRate(double sampleRate) {
  SDT_sampleRate = sampleRate;
  if (SDT_sampleRate > SDT_MICRO) SDT_timeStep = 1.0 / sampleRate;
}

unsigned int SDT_argMax(double *x, unsigned int n, double *maxOut) {
  double max;
  unsigned int i, argMax;

  max = x[0];
  argMax = 0;
  for (i = 1; i < n; i++) {
    if (x[i] > max) {
      max = x[i];
      argMax = i;
    }
  }
  if (maxOut) *maxOut = max;
  return argMax;
}

unsigned int SDT_argMin(double *x, unsigned int n, double *minOut) {
  double min;
  unsigned int i, argMin;

  min = x[0];
  argMin = 0;
  for (i = 1; i < n; i++) {
    if (x[i] < min) {
      min = x[i];
      argMin = i;
    }
  }
  if (minOut) *minOut = min;
  return argMin;
}

double SDT_average(double *x, unsigned int n) {
  double sum;
  unsigned int i;

  sum = 0;
  for (i = 0; i < n; i++) {
    sum += x[i];
  }
  return sum / n;
}

unsigned int SDT_bitReverse(unsigned int u, unsigned int bits) {
  u = ((u >> 0x01) & 0x55555555) | ((u & 0x55555555) << 0x01);
  u = ((u >> 0x02) & 0x33333333) | ((u & 0x33333333) << 0x02);
  u = ((u >> 0x04) & 0x0F0F0F0F) | ((u & 0x0F0F0F0F) << 0x04);
  u = ((u >> 0x08) & 0x00FF00FF) | ((u & 0x00FF00FF) << 0x08);
  u = (u >> 0x10) | (u << 0x10);
  return u >> (sizeof(u) * CHAR_BIT - bits);
}

void SDT_blackman(double *sig, int n) {
  int i, j;
  double w, scale;

  for (i = 0; i < n / 2; i++) {
    j = n - i - 1;
    w = SDT_TWOPI * i / (n - 1);
    scale = 0.42 - 0.5 * cos(w) + 0.08 * cos(2 * w);
    sig[i] *= scale;
    sig[j] *= scale;
  }
}

long SDT_clip(long x, long min, long max) {
  if (x < min)
    x = min;
  else if (x > max)
    x = max;
  return x;
}

double SDT_expRand(double lambda) { return -log(1.0 - SDT_frand()) / lambda; }

double SDT_fclip(double x, double min, double max) {
  x = fmax(min, x);
  x = fmin(x, max);
  return x;
}

double SDT_frand() { return rand() / ((double)RAND_MAX + 1); }

void SDT_gaussian1D(double *x, double sigma, int n) {
  double mid, sum, det, num;
  int i;

  mid = 0.5 * n;
  sum = 0.0;
  det = 2.0 * sigma * sigma * n;
  for (i = 0; i < n; i++) {
    num = i - mid + 0.5;
    x[i] = exp(-num * num / det);
    sum += x[i];
  }
  for (i = 0; i < n; i++) {
    x[i] /= sum;
  }
}

double SDT_gravity(double mass) { return SDT_EARTH * mass; }

void SDT_hanning(double *sig, int n) {
  int i, j;
  double scale;

  for (i = 0; i < n / 2; i++) {
    j = n - i - 1;
    scale = 0.5 - 0.5 * cos(SDT_TWOPI * i / (n - 1));
    sig[i] *= scale;
    sig[j] *= scale;
  }
}

void SDT_haar(double *sig, long n) {
  double tmp[n];
  long x, i, j, k, l;

  memcpy(tmp, sig, n * sizeof(double));
  n /= 2;
  for (x = 0; x < n; x++) {
    i = x;
    j = i + n;
    k = 2 * x;
    l = k + 1;
    sig[i] = (tmp[k] + tmp[l]) / SDT_SQRT2;
    sig[j] = (tmp[k] - tmp[l]) / SDT_SQRT2;
  }
}

void SDT_ihaar(double *sig, long n) {
  double tmp[n];
  long x, i, j, k, l;

  memcpy(tmp, sig, n * sizeof(double));
  n /= 2;
  for (x = 0; x < n; x++) {
    i = 2 * x;
    j = i + 1;
    k = x;
    l = k + n;
    sig[i] = (tmp[k] + tmp[l]) / SDT_SQRT2;
    sig[j] = (tmp[k] - tmp[l]) / SDT_SQRT2;
  }
}

int SDT_isHole(double *x, unsigned int index, unsigned int radius) {
  int i;

  for (i = 1; i <= radius; i++) {
    if (x[index - i] <= x[index]) return 0;
    if (x[index + i] < x[index]) return 0;
  }
  return 1;
}

int SDT_isPeak(double *x, unsigned int index, unsigned int radius) {
  int i;

  for (i = 1; i <= radius; i++) {
    if (x[index - i] >= x[index] || x[index + i] > x[index]) return 0;
  }
  return 1;
}

double SDT_kinetic(double mass, double velocity) {
  return 0.5 * mass * velocity * velocity;
}

double SDT_max(double *x, unsigned int n) {
  double max;
  unsigned int i;

  max = x[0];
  for (i = 1; i < n; i++) {
    if (x[i] > max) {
      max = x[i];
    }
  }
  return max;
}

double SDT_min(double *x, unsigned int n) {
  double min;
  unsigned int i;

  min = x[0];
  for (i = 1; i < n; i++) {
    if (x[i] < min) {
      min = x[i];
    }
  }
  return min;
}

unsigned int SDT_nextPow2(unsigned int u) {
  return 1 << (unsigned int)ceil(log2(u));
}

double SDT_normalize(double x, double min, double max) {
  return (x - min) / (max - min);
}

void SDT_normalizeWindow(double *sig, int n) {
  double sum;
  int i;

  sum = 0.0;
  for (i = 0; i < n; i++) {
    sum += sig[i];
  }
  for (i = 0; i < n; i++) {
    sig[i] /= sum;
  }
}

void SDT_ones(double *sig, int n) {
  int i;

  for (i = 0; i < n; i++) {
    sig[i] = 1.0;
  }
}

double SDT_rank(double *x, int n, int k) {
  int i, j, l, r;
  double a[n], pivot, swap;

  for (i = 0; i < n; i++) {
    a[i] = x[i];
  }

  l = 0;
  r = n - 1;
  while (l < r) {
    pivot = a[k];
    i = l;
    j = r;
    while (1) {
      while (a[i] < pivot) i++;
      while (pivot < a[j]) j--;
      if (i <= j) {
        swap = a[i];
        a[i] = a[j];
        a[j] = swap;
        i++;
        j--;
      }
      if (i > j) break;
    }
    if (j < k) l = i;
    if (k < i) r = j;
  }
  return a[k];
}

void SDT_removeDC(double *sig, int n) {
  double avg;
  int i;

  avg = 0.0;
  for (i = 0; i < n; i++) {
    avg += sig[i];
  }
  avg /= n;
  for (i = 0; i < n; i++) {
    sig[i] -= avg;
  }
}

int SDT_roi(double *sig, int *peaks, int *bounds, int d, int n) {
  int i, j, isPeak, nPeaks;
  double min;

  nPeaks = 0;
  for (i = 0; i < n; i++) {
    isPeak = 1;
    for (j = 1; j <= d; j++) {
      if ((i - j >= 0 && sig[i - j] >= sig[i]) ||
          (i + j < n && sig[i + j] >= sig[i])) {
        isPeak = 0;
        break;
      }
    }
    if (isPeak) {
      peaks[nPeaks] = i;
      nPeaks += 1;
    }
  }
  bounds[0] = 0;
  for (i = 1; i < nPeaks; i++) {
    min = sig[peaks[i - 1]];
    bounds[i] = peaks[i - 1];
    for (j = peaks[i - 1] + 1; j < peaks[i]; j++) {
      if (sig[j] < min) {
        min = sig[j];
        bounds[i] = j;
      }
    }
  }
  bounds[nPeaks] = n;
  return nPeaks;
}

double SDT_samplesInAir(double length) {
  return fmax(0.0, length) / SDT_MACH1 * SDT_sampleRate;
}

double SDT_samplesInAir_inv(double samples) {
  return samples * SDT_MACH1 / SDT_sampleRate;
}

double SDT_scale(double x, double srcMin, double srcMax, double dstMin,
                 double dstMax, double gamma) {
  return pow((x - srcMin) / (srcMax - srcMin), gamma) * (dstMax - dstMin) +
         dstMin;
}

int SDT_signum(double x) {
  int result;

  if (x < 0)
    result = -1;
  else if (x == 0)
    result = 0;
  else
    result = 1;
  return result;
}

void SDT_sinc(double *sig, double f, int n) {
  // Avoid division by zero
  if (fabs(f) < SDT_MICRO) return;
  /* Multiply by PI, but t increases by 2. So, the effective
  ** angular velocity id 2 PI f radians per sample */
  const double w = SDT_PI * f;
  int t, i, j;
  double x;

  t = (n + 1) % 2;  // Even?
  j = n / 2;        // Right midpoint
  i = j - t;        // Left midpoint
  // If odd, skip middle point (t = 0), because x = 1
  t = (t) ? 1 : 2;
  for (; j < n; t += 2, --i, ++j) {
    x = t * w;
    x = sin(x) / x;
    sig[i] *= x;
    sig[j] *= x;
  }
}

double SDT_truePeakPos(double *sig, int peak) {
  double a, b, c;

  a = sig[peak - 1];
  b = sig[peak];
  c = sig[peak + 1];
  return peak + 0.5 * (a - c) / (a - 2.0 * b + c);
}

double SDT_truePeakValue(double *sig, int peak) {
  double a, b, c;

  a = sig[peak - 1];
  b = sig[peak];
  c = sig[peak + 1];
  return b + 0.5 * (0.5 * ((c - a) * (c - a))) / (2 * b - a - c);
}

double SDT_weightedAverage(double *values, double *weights, unsigned int n) {
  double sumValues, sumWeights;
  unsigned int i;

  sumValues = 0;
  sumWeights = 0;
  for (i = 0; i < n; i++) {
    sumValues += values[i] * weights[i];
    sumWeights += weights[i];
  }
  return (sumWeights > SDT_MICRO) ? sumValues / sumWeights : 0.0;
}

double SDT_wrap(double x) {
  x += SDT_PI;
  x = fmod(x, SDT_TWOPI);
  if (x < 0.0) x += SDT_TWOPI;
  return x - SDT_PI;
}

void SDT_zeros(double *sig, int n) {
  memset((void *)sig, 0, sizeof(double) * n);
}

static int _SDT_sprintTime(char *s, size_t n) {
  time_t t = time(NULL);
  struct tm *tm = localtime(&t);
  return strftime(s, n, "[%Y-%m-%d %H:%M:%S]", tm);
}

int SDT_eprintf(const char *fmt, ...) {
  va_list args;
  va_start(args, fmt);
  int r = vfprintf(stderr, fmt, args);
  va_end(args);
  return r;
}

#define N_LOGGERS 5
static int (*_SDT_log_inner[N_LOGGERS])(const char *, ...) = {0, 0, 0, 0, 0};
static int _SDT_log_newlines[N_LOGGERS] = {0, 0, 0, 0, 0};

void SDT_setLogger(int level, int (*print_func)(const char *, ...),
                   int newline) {
  if (level >= 0 && level < N_LOGGERS) {
    _SDT_log_inner[level] = print_func;
    _SDT_log_newlines[level] = newline;
  }
}

int (*SDT_getLogger(int level, int *newline))(const char *, ...) {
  int (*p)(const char *, ...) = 0;
  if (level >= 0 && level < N_LOGGERS) {
    p = _SDT_log_inner[level];
    if (newline) *newline = _SDT_log_newlines[level];
  } else if (newline)
    *newline = 0;
  return (p) ? p : &SDT_eprintf;
}

static int SDT_vsnlog(char *s, size_t n, int newline, int level,
                      const char *file, unsigned int line, const char *func,
                      const char *fmt, va_list arg) {
  int n_chars = 0, i;
  n /= sizeof(char);

  i = _SDT_sprintTime(s + n_chars, sizeof(char) * (n - n_chars));

  if (i >= 0 && (n_chars += i) < n) {
    char *log_level_prefix;
    switch (level) {
      case SDT_LOG_LEVEL_VERBOSE:
        log_level_prefix = "::VERBOSE";
        break;
      case SDT_LOG_LEVEL_DEBUG:
        log_level_prefix = "::DEBUG  ";
        break;
      case SDT_LOG_LEVEL_INFO:
        log_level_prefix = "::INFO   ";
        break;
      case SDT_LOG_LEVEL_WARN:
        log_level_prefix = "::WARN   ";
        break;
      case SDT_LOG_LEVEL_ERROR:
        log_level_prefix = "::ERROR  ";
        break;
      default:
        log_level_prefix = "         ";
        break;
    }
    i = snprintf(s + n_chars, sizeof(char) * (n - n_chars), "%s",
                 log_level_prefix);
  }

  if (i >= 0 && (n_chars += i) < n)
    i = (file && func) ? snprintf(s + n_chars, sizeof(char) * (n - n_chars),
                                  " %s:%d %s() ", file, line, func)
                       : 0;

  if (i >= 0 && (n_chars += i) < n)
    i = vsnprintf(s + n_chars, sizeof(char) * (n - n_chars), fmt, arg);

  // Error
  if (i < 0) return i;
  // Overflow: make sure terminating character is there (and a newline,
  // for good measure)
  if ((n_chars += i) >= n) {
    s[n - 2] = '\n';
    s[n - 1] = 0;
    n_chars = n;
  }
  if (newline) {
    // If logger automatically puts a newline at the end,
    // then remove newline if it is the last character
    int s_len = strlen(s);
    if (s[s_len - 1] == '\n') s[s_len - 1] = 0;
  }
  return n_chars;
}

int SDT_log(int level, const char *file, unsigned int line, const char *func,
            const char *fmt, ...) {
  if (level > SDT_getLogLevelFromEnv()) return 0;
  int newline = 0;
  static char _SDT_logBuffer[MAXSDTSTRING];
  int (*log)(const char *, ...) = SDT_getLogger(level, &newline);
  va_list args;
  va_start(args, fmt);
  SDT_vsnlog(_SDT_logBuffer, sizeof(char) * MAXSDTSTRING, newline, level, file,
             line, func, fmt, args);
  va_end(args);
  return log("%s", _SDT_logBuffer);
}

int SDT_isVerbose() { return SDT_VERBOSE_IF_ELSE(1, 0); }

#define _SDT_LOG_LEVEL_ENV_CASE(LEVEL) \
  if (!strcmp(level_name, #LEVEL)) level = SDT_LOG_LEVEL_##LEVEL;

int SDT_getLogLevelFromEnv() {
  static int level = SDT_LOG_LEVEL_QUIET - 1;
  // Only read the first time
  if (level >= SDT_LOG_LEVEL_QUIET) return level;

  const char *level_name = getenv("SDT_LOG_LEVEL");
  if (level_name) {
    _SDT_LOG_LEVEL_ENV_CASE(QUIET)             //
    else _SDT_LOG_LEVEL_ENV_CASE(ERROR)        //
        else _SDT_LOG_LEVEL_ENV_CASE(WARN)     //
        else _SDT_LOG_LEVEL_ENV_CASE(INFO)     //
        else _SDT_LOG_LEVEL_ENV_CASE(DEBUG)    //
        else _SDT_LOG_LEVEL_ENV_CASE(VERBOSE)  //
  }
  if (level < SDT_LOG_LEVEL_QUIET) {
    level = SDT_LOG_LEVEL_INFO;
    if (level_name) {
      SDT_LOGA(WARN,
               "Unsupported log level name from environment variable: "
               "SDT_LOG_LEVEL=%s\n",
               level_name);
    }
  }
  SDT_LOGA(DEBUG, "SDT_LOG_LEVEL=%d\n", level);
  return level;
}

/* Upstream source: src/SDTComplex.c */
#line 1 "src/SDTComplex.c"

/* Already included: src/SDTComplex.h */

#line 1 "src/SDTComplex.c"

#include <math.h>
#include <stdlib.h>

/* Already included: src/SDTCommon.h */

#line 4 "src/SDTComplex.c"


SDTComplex SDTComplex_car(double real, double imag) {
  SDTComplex x;

  x.r = real;
  x.i = imag;
  return x;
}

SDTComplex SDTComplex_exp(double phase) {
  SDTComplex x;

  x.r = cos(phase);
  x.i = sin(phase);
  return x;
}

double SDTComplex_abs(SDTComplex a) {
  double x;

  x = sqrt(a.r * a.r + a.i * a.i);
  return x;
}

double SDTComplex_angle(SDTComplex a) {
  double x;

  x = atan2(a.i, a.r);
  return x;
}

SDTComplex SDTComplex_conj(SDTComplex a) {
  SDTComplex x;

  x.r = a.r;
  x.i = -a.i;
  return x;
}

SDTComplex SDTComplex_add(SDTComplex a, SDTComplex b) {
  SDTComplex x;

  x.r = a.r + b.r;
  x.i = a.i + b.i;
  return x;
}

SDTComplex SDTComplex_sub(SDTComplex a, SDTComplex b) {
  SDTComplex x;

  x.r = a.r - b.r;
  x.i = a.i - b.i;
  return x;
}

SDTComplex SDTComplex_mult(SDTComplex a, SDTComplex b) {
  SDTComplex x;

  x.r = a.r * b.r - a.i * b.i;
  x.i = a.i * b.r + a.r * b.i;
  return x;
}

SDTComplex SDTComplex_div(SDTComplex a, SDTComplex b) {
  SDTComplex x;
  double d;

  d = b.r * b.r + b.i * b.i;
  x.r = (a.r * b.r + a.i * b.i) / d;
  x.i = (a.i * b.r - a.r * b.i) / d;
  return x;
}

SDTComplex SDTComplex_addReal(SDTComplex a, double b) {
  SDTComplex x;

  x.r = a.r + b;
  x.i = a.i;
  return x;
}

SDTComplex SDTComplex_subReal(SDTComplex a, double b) {
  SDTComplex x;

  x.r = a.r - b;
  x.i = a.i;
  return x;
}

SDTComplex SDTComplex_realSub(double a, SDTComplex b) {
  SDTComplex x;

  x.r = a - b.r;
  x.i = -b.i;
  return x;
}

SDTComplex SDTComplex_multReal(SDTComplex a, double b) {
  SDTComplex x;

  x.r = a.r * b;
  x.i = a.i * b;
  return x;
}

SDTComplex SDTComplex_divReal(SDTComplex a, double b) {
  SDTComplex x;
  double d;

  d = b * b;
  x.r = (a.r * b) / d;
  x.i = (a.i * b) / d;
  return x;
}

SDTComplex SDTComplex_realDiv(double a, SDTComplex b) {
  SDTComplex x;
  double d;

  d = b.r * b.r + b.i * b.i;
  x.r = (a * b.r) / d;
  x.i = (-a * b.i) / d;
  return x;
}

/* Upstream source: src/SDTControl.c */
#line 1 "src/SDTControl.c"

/* Upstream source: src/SDTControl.h */
#line 1 "src/SDTControl.h"

/* Already included: src/SDTCommonMacros.h */

#line 1 "src/SDTControl.h"


/* Already included: src/SDTJSON.h */

#line 2 "src/SDTControl.h"


/** @file SDTControl.h
@defgroup control SDTControl.h: Compound solid interactions
Objects designed to provide a temporal control layer over basic mechanical
interactions, to simulate complex textures, evolving patterns and compound sound
events.
@{ */

#ifndef SDT_CONTROL_H
#define SDT_CONTROL_H

#ifdef __cplusplus
extern "C" {
#endif

/** @defgroup bouncing Bouncing
Control layer for the impact model, generating (irregular) bouncing sonic
textures. The output should be used to control the impact velocity between two
resonators.
@{ */

/** @brief Opaque data structure for the bouncing process. */
typedef struct SDTBouncing SDTBouncing;

/** @brief Object constructor.
@return Pointer to the new instance */
extern SDTBouncing *SDTBouncing_new();

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTBouncing_free(SDTBouncing *x);

/** @brief Deep-copies a bouncing process.
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTBouncing *SDTBouncing_copy(SDTBouncing *dest, const SDTBouncing *src,
                                     unsigned char unsafe);

/** @brief Registers a bouncing process into the bouncing processes list with a
unique ID.
@param[in] x Bouncing instance to register
@param[in] key Unique ID assigned to the bouncing process instance
@return Zero on success, otherwise one */
extern int SDT_registerBouncing(SDTBouncing *x, const char *key);

/** @brief Queries the bouncing processes list by its unique ID.
If a bouncing process with the ID is present, a pointer to the bouncing process
is returned. Otherwise, a NULL pointer is returned.
@param[in] key Unique ID assigned to the bouncing process instance
@return Bouncing instance pointer */
extern SDTBouncing *SDT_getBouncing(const char *key);

/** @brief Unregisters a bouncing process from the bouncing processes list. If a
bouncing process with the given ID is present, it is unregistered from the list.
@param[in] key Unique ID of the bouncing process instance to unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterBouncing(const char *key);

/** @brief Gets the coefficient of restitution.
@return Coefficient of restitution of the bouncing process */
extern double SDTBouncing_getRestitution(const SDTBouncing *x);

/** @brief Gets the initial height of the falling object.
@return Object height, in m. */
extern double SDTBouncing_getHeight(const SDTBouncing *x);

/** @brief Gets the irregularity of the shape of the object.
@return Object shape irregularity (deviation from a spherical shape) [0,1] */
extern double SDTBouncing_getIrregularity(const SDTBouncing *x);

/** @brief Represent a bouncing process as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTBouncing_toJSON(const SDTBouncing *x);

/** @brief Initialize a bouncing process from a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern SDTBouncing *SDTBouncing_fromJSON(const json_value *x);

/** @brief Set parameters of a bouncing process from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTBouncing *SDTBouncing_setParams(SDTBouncing *x, const json_value *j,
                                          unsigned char unsafe);

/** @brief Sets the coefficient of restitution.
@param[in] f Coefficient of restitution of the bouncing process */
extern void SDTBouncing_setRestitution(SDTBouncing *x, double f);

/** @brief Sets the initial height of the falling object.
@param[in] f Object height, in m. */
extern void SDTBouncing_setHeight(SDTBouncing *x, double f);

/** @brief Sets the irregularity of the shape of the object.
@param[in] f Object shape irregularity (deviation from a spherical shape) [0,1]
*/
extern void SDTBouncing_setIrregularity(SDTBouncing *x, double f);

/** @brief Resets the bouncing process, restoring its initial energy */
extern void SDTBouncing_reset(SDTBouncing *x);

/** @brief Single iteration of the whole buncing process.
Call this routine in a loop to simulate the bouncing process.
The loop should end when SDTBouncing_hasFinished() returns true.
@return Impact velocity of the bounce */
extern double SDTBouncing_dsp(SDTBouncing *x);

/** @brief Checks if the bouncing process is finished, i.e. if the remaining
energy is 0.
@return 1 (true) if the remaining energy is <= 0, 0 (false) otherwise. */
extern int SDTBouncing_hasFinished(SDTBouncing *x);

/** @} */

/** @defgroup breaking Breaking
Control layer for the impact model, generating breaking sonic textures.
Two main outputs are exposed: energy and size. The former should be used to
control the impact velocity, the latter should be used to control the size of
the resonators.
@{ */

/** @brief Opaque data structure for the breaking object. */
typedef struct SDTBreaking SDTBreaking;

/** @brief Object constructor.
@return Pointer to the new instance */
extern SDTBreaking *SDTBreaking_new();

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTBreaking_free(SDTBreaking *x);

/** @brief Deep-copies a breaking process.
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTBreaking *SDTBreaking_copy(SDTBreaking *dest, const SDTBreaking *src,
                                     unsigned char unsafe);

/** @brief Registers a breaking process into the breaking processes list with a
unique ID.
@param[in] x Breaking instance to register
@param[in] key Unique ID assigned to the breaking process instance
@return Zero on success, otherwise one */
extern int SDT_registerBreaking(SDTBreaking *x, const char *key);

/** @brief Queries the breaking processes list by its unique ID.
If a breaking process with the ID is present, a pointer to the breaking process
is returned. Otherwise, a NULL pointer is returned.
@param[in] key Unique ID assigned to the breaking process instance
@return Breaking instance pointer */
extern SDTBreaking *SDT_getBreaking(const char *key);

/** @brief Unregisters a breaking process from the breaking processes list. If a
breaking process with the given ID is present, it is unregistered from the list.
@param[in] key Unique ID of the breaking process instance to unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterBreaking(const char *key);

/** @brief Gets the total stored energy.
@return Total stored energy of the breaking process */
extern double SDTBreaking_getStoredEnergy(const SDTBreaking *x);

/** @brief Gets the crushing energy.
@return Average energy of the micro impacts */
extern double SDTBreaking_getCrushingEnergy(const SDTBreaking *x);

/** @brief Gets the event density.
@return Event density of the breaking process */
extern double SDTBreaking_getGranularity(const SDTBreaking *x);

/** @brief Gets the amount of progressive fragmentation.
@return Amount of progressive fragmentation of the object during the breaking
process */
extern double SDTBreaking_getFragmentation(const SDTBreaking *x);

/** @brief Represent a breaking process as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTBreaking_toJSON(const SDTBreaking *x);

/** @brief Initialize a breaking process from a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern SDTBreaking *SDTBreaking_fromJSON(const json_value *x);

/** @brief Set parameters of a breaking process from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTBreaking *SDTBreaking_setParams(SDTBreaking *x, const json_value *j,
                                          unsigned char unsafe);

/** @brief Sets the total energy stored in the object.
@param[in] f Total stored energy consumed by the micro impacts, in N */
extern void SDTBreaking_setStoredEnergy(SDTBreaking *x, double f);

/** @brief Sets the crushing energy.
@param[in] f Average energy of the micro impacts, compared to the global energy
of the process, in N */
extern void SDTBreaking_setCrushingEnergy(SDTBreaking *x, double f);

/** @brief Sets the event density of the breaking process.
@param[in] f Event density [0, 1] */
extern void SDTBreaking_setGranularity(SDTBreaking *x, double f);

/** @brief Sets the amount of progressive fragmentation of the object during the
process.
@param[in] f Object fragmentation [0, 1] */
extern void SDTBreaking_setFragmentation(SDTBreaking *x, double f);

/** @brief Resets the breaking process, restoring its initial energy
and triggering the first micro impact.
@param[out] outs Pointer to the output array: impact energy and fragment size */
extern void SDTBreaking_reset(SDTBreaking *x);

/** @brief Single iteration of the whole breaking process.
Call this routine in a loop to simulate a breaking process.
The loop should end when SDTBreaking_hasFinished() returns true.
@param[out] outs Pointer to the output array: impact energy and fragment size */
extern void SDTBreaking_dsp(SDTBreaking *x, double *outs);

/** @brief Checks if the breaking process is finished, i.e. if the remaining
energy is 0.
@return 1 (true) if the remaining energy is <= 0, 0 (false) otherwise. */
extern int SDTBreaking_hasFinished(SDTBreaking *x);

/** @} */

/** @defgroup crumpling Crumpling
Control layer for the impact model, generating crumpling sonic textures.
Two main outputs are exposed: energy and size. The former should be used to
control the impact velocity, the latter should be used to control the size of
the resonators.
@{ */

/** @brief Opaque data structure for the crumpling object. */
typedef struct SDTCrumpling SDTCrumpling;

/** @brief Object constructor.
@return Pointer to the new instance */
extern SDTCrumpling *SDTCrumpling_new();

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTCrumpling_free(SDTCrumpling *x);

/** @brief Deep-copies a crumpling process.
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTCrumpling *SDTCrumpling_copy(SDTCrumpling *dest,
                                       const SDTCrumpling *src,
                                       unsigned char unsafe);

/** @brief Registers a crumpling process into the crumpling processes list with
a unique ID.
@param[in] x Crumpling process instance to register
@param[in] key Unique ID assigned to the crumpling process instance
@return Zero on success, otherwise one */
extern int SDT_registerCrumpling(SDTCrumpling *x, const char *key);

/** @brief Queries the crumpling processes list by its unique ID.
If a crumpling process with the ID is present, a pointer to the crumpling
process is returned. Otherwise, a NULL pointer is returned.
@param[in] key Unique ID assigned to the crumpling process instance
@return Crumpling process instance pointer */
extern SDTCrumpling *SDT_getCrumpling(const char *key);

/** @brief Unregisters a crumpling process from the crumpling processes list. If
a crumpling process with the given ID is present, it is unregistered from the
list.
@param[in] key Unique ID of the crumpling process instance to
unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterCrumpling(const char *key);

/** @brief Represent a crumpling process as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTCrumpling_toJSON(const SDTCrumpling *x);

/** @brief Initialize a crumpling process from a JSON object.
@param[in] x JSON object
@return Pointer to the instance */
extern SDTCrumpling *SDTCrumpling_fromJSON(const json_value *x);

/** @brief Set parameters of a crumpling process from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTCrumpling *SDTCrumpling_setParams(SDTCrumpling *x,
                                            const json_value *j,
                                            unsigned char unsafe);

/** @brief Gets the crushing energy.
@param[in] x Pointer to the instance
@return Average energy of the micro impacts */
extern double SDTCrumpling_getCrushingEnergy(const SDTCrumpling *x);

/** @brief Gets the event density of the crumpling process.
@param[in] x Pointer to the instance
@return Event density */
extern double SDTCrumpling_getGranularity(const SDTCrumpling *x);

/** @brief Gets the amount of fragmentation of the object during the process.
@param[in] x Pointer to the instance
@return Object fragmentation */
extern double SDTCrumpling_getFragmentation(const SDTCrumpling *x);

/** @brief Sets the crushing energy.
@param[in] f Average energy of the micro impacts, compared to the global energy
of the process [0, 1] */
extern void SDTCrumpling_setCrushingEnergy(SDTCrumpling *x, double f);

/** @brief Sets the event density of the crumpling process.
@param[in] f Event density [0, 1] */
extern void SDTCrumpling_setGranularity(SDTCrumpling *x, double f);

/** @brief Sets the amount of fragmentation of the object during the process.
@param[in] f Object fragmentation [0, 1] */
extern void SDTCrumpling_setFragmentation(SDTCrumpling *x, double f);

/** @brief Single iteration of a crumpling process.
Call this routine in a loop to simulate a crumpling process.
Unlike in the breaking algorithm, iterations do not cause energy loss and the
process can continue indefinitely until explicitly interrupted.
@param[out] outs Pointer to the output array: impact energy and fragment size */
extern void SDTCrumpling_dsp(SDTCrumpling *x, double *outs);

/** @} */

/** @defgroup rolling Rolling
Control layer for the impact model, generating rolling sonic textures.
The output is a force, which should be applied to an inertial mass hitting a
resonator.
@{ */

/** @brief Opaque data structure for the rolling object */
typedef struct SDTRolling SDTRolling;

/** @brief Object constructor.
@return Pointer to the new instance */
extern SDTRolling *SDTRolling_new();

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTRolling_free(SDTRolling *x);

/** @brief Deep-copies a rolling object
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTRolling *SDTRolling_copy(SDTRolling *dest, const SDTRolling *src,
                                   unsigned char unsafe);

/** @brief Registers a rolling object into the rolling objects list with a
unique ID.
@param[in] x Rolling process instance to register
@param[in] key Unique ID assigned to the rolling object instance
@return Zero on success, otherwise one */
extern int SDT_registerRolling(SDTRolling *x, const char *key);

/** @brief Queries the rolling objects list by its unique ID. If a rolling
object with the ID is present, a pointer to the rolling object is returned.
Otherwise, a NULL pointer is returned.
@param[in] key Unique ID assigned to the rolling object instance
@return Rolling process instance pointer */
extern SDTRolling *SDT_getRolling(const char *key);

/** @brief Unregisters a rolling object from the rolling objects list. If a
rolling object with the given ID is present, it is unregistered from the list.
@param[in] key Unique ID of the rolling object instance to unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterRolling(const char *key);

/** @brief Gets the grain of the surface.
@return Surface grain */
extern double SDTRolling_getGrain(const SDTRolling *x);

/** @brief Gets the average bump depth.
@return Average depth of the surface bumps */
extern double SDTRolling_getDepth(const SDTRolling *x);

/** @brief Gets the rolling mass.
@return Mass of the rolling object, in Kg */
extern double SDTRolling_getMass(const SDTRolling *x);

/** @brief Gets the rolling velocity.
@return Rolling velocity */
extern double SDTRolling_getVelocity(const SDTRolling *x);

/** @brief Represent a rolling object as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTRolling_toJSON(const SDTRolling *x);

/** @brief Initialize a rolling object from a JSON object.
@param[in] x JSON object
@return Pointer to the instance */
extern SDTRolling *SDTRolling_fromJSON(const json_value *x);

/** @brief Set parameters of a rolling object from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTRolling *SDTRolling_setParams(SDTRolling *x, const json_value *j,
                                        unsigned char unsafe);

/** @brief Sets the grain of the surface.
This parameter affects the density of the micro-impacts:
Lower values result in a bumpier rolling,
higher values result in a smoother rolling.
@param[in] f Surface grain [0, 1] */
extern void SDTRolling_setGrain(SDTRolling *x, double f);

/** @brief Sets the average bump depth.
This parameter affects the energy of the micro-impacts.
@param[in] f Average depth of the surface bumps */
extern void SDTRolling_setDepth(SDTRolling *x, double f);

/** @brief Sets the rolling mass.
The mass parameter of the controlled object should be updated accordingly.
@param[in] f Mass of the rolling object, in Kg */
extern void SDTRolling_setMass(SDTRolling *x, double f);

/** @brief Sets the rolling velocity.
@param[in] f Rolling velocity */
extern void SDTRolling_setVelocity(SDTRolling *x, double f);

/** @brief Signal processing routine.
Call this function at sample rate to compute the force acting on the rolling
object.
@param[in] in Surface profile, as an audio signal
@return Normal force on the exciter */
extern double SDTRolling_dsp(SDTRolling *x, double in);

/** @} */

/** @defgroup scraping Scraping
Control layer for resonators, generating scraping sonic textures.
The output is a force, which should be applied directly to a single resonator.
Interactors are not needed, although friction with another solid can be used to
add a rubbing character to the sound.
@{ */

/** @brief Opaque data structure for the scraping object */
typedef struct SDTScraping SDTScraping;

/** @brief Object constructor.
@return Pointer to the new instance */
extern SDTScraping *SDTScraping_new();

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTScraping_free(SDTScraping *x);

/** @brief Deep-copies a scraping object
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTScraping *SDTScraping_copy(SDTScraping *dest, const SDTScraping *src,
                                     unsigned char unsafe);

/** @brief Registers a scraping object into the scraping objects list with
a unique ID.
@param[in] x Scraping process instance to register
@param[in] key Unique ID assigned to the scraping object instance
@return Zero on success, otherwise one */
extern int SDT_registerScraping(SDTScraping *x, const char *key);

/** @brief Queries the scraping objects list by its unique ID.
If a scraping object with the ID is present, a pointer to the scraping object is
returned. Otherwise, a NULL pointer is returned.
@param[in] key Unique ID assigned to the scraping object instance
@return Scraping process instance pointer */
extern SDTScraping *SDT_getScraping(const char *key);

/** @brief Unregisters a scraping object from the scraping objects list. If a
scraping object with the given ID is present, it is unregistered from the list.
@param[in] key Unique ID of the scraping object instance to unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterScraping(const char *key);

/** @brief Gets the grain of the surface.
@return Surface grain */
extern double SDTScraping_getGrain(const SDTScraping *x);

/** @brief Gets the normal force of the scraping probe.
@return Normal force of the scraping probe on the resonating surface */
extern double SDTScraping_getForce(const SDTScraping *x);

/** @brief Gets the scraping velocity.
@return Scraping velocity */
extern double SDTScraping_getVelocity(const SDTScraping *x);

/** @brief Represent a scraping object as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTScraping_toJSON(const SDTScraping *x);

/** @brief Initialize a scraping object from a JSON object.
@param[in] x JSON object
@return Pointer to the instance */
extern SDTScraping *SDTScraping_fromJSON(const json_value *x);

/** @brief Set parameters of a scraping object from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTScraping *SDTScraping_setParams(SDTScraping *x, const json_value *j,
                                          unsigned char unsafe);

/** @brief Sets the grain of the surface.
This parameter affects the density of the micro-impacts:
Lower values result in a rougher scraping,
higher values result in a smoother scraping.
@param[in] f Surface grain [0, 1] */
extern void SDTScraping_setGrain(SDTScraping *x, double f);

/** @brief Sets the normal force of the scraping probe on the surface.
This parameter affects the energy of the micro-impacts.
@param[in] f Normal force of the scraping probe on the resonating surface */
extern void SDTScraping_setForce(SDTScraping *x, double f);

/** @brief Sets the scraping velocity.
@param[in] f Probe velocity */
extern void SDTScraping_setVelocity(SDTScraping *x, double f);

/** @brief Signal processing routine.
Call this function at sample rate to compute the force acting on the scraped
surface.
@param[in] in Surface profile, as an audio signal
@return Normal force on the resonator */
extern double SDTScraping_dsp(SDTScraping *x, double in);

/** @} */

#ifdef __cplusplus
};
#endif

#endif

/** @} */
#line 1 "src/SDTControl.c"


#include <math.h>
#include <stdlib.h>

/* Already included: src/SDTCommon.h */

#line 6 "src/SDTControl.c"


/* Already included: src/SDTStructs.h */

#line 7 "src/SDTControl.c"


#define UNDERSHOOT 0.1
#define OVERSHOOT 10.0

double SDT_groundDecay(double grain, double velocity) {
  return SDT_fclip(2.0 * grain * fabs(velocity), 0.0, 2.0);
}

struct SDTBouncing {
  double restitution, height, irregularity, targetVelocity, currentVelocity;
};

SDTBouncing *SDTBouncing_new() {
  SDTBouncing *x;

  x = (SDTBouncing *)malloc(sizeof(SDTBouncing));
  x->restitution = 0.0;
  x->height = 0.0;
  x->irregularity = 0.0;
  x->targetVelocity = 0.0;
  x->currentVelocity = 0.0;
  return x;
}

void SDTBouncing_free(SDTBouncing *x) { free(x); }

_SDT_COPY_FUNCTION(Bouncing)

_SDT_HASHMAP_FUNCTIONS(Bouncing)

json_value *SDTBouncing_toJSON(const SDTBouncing *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "restitution",
                   json_double_new(SDTBouncing_getRestitution(x)));
  json_object_push(obj, "height", json_double_new(SDTBouncing_getHeight(x)));
  json_object_push(obj, "irregularity",
                   json_double_new(SDTBouncing_getIrregularity(x)));
  return obj;
}

SDTBouncing *SDTBouncing_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;
  SDTBouncing *y = SDTBouncing_new();
  return SDTBouncing_setParams(y, x, 0);
}

SDTBouncing *SDTBouncing_setParams(SDTBouncing *x, const json_value *j,
                                   unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_DOUBLE_FROM_JSON(Bouncing, x, j, Restitution, restitution);
  _SDT_SET_DOUBLE_FROM_JSON(Bouncing, x, j, Height, height);
  _SDT_SET_DOUBLE_FROM_JSON(Bouncing, x, j, Irregularity, irregularity);

  return x;
}

double SDTBouncing_getRestitution(const SDTBouncing *x) {
  return x->restitution;
}

double SDTBouncing_getHeight(const SDTBouncing *x) { return x->height; }

double SDTBouncing_getIrregularity(const SDTBouncing *x) {
  return x->irregularity;
}

void SDTBouncing_setRestitution(SDTBouncing *x, double f) {
  x->restitution = SDT_fclip(f, 0.0, 1.0);
}

void SDTBouncing_setHeight(SDTBouncing *x, double f) {
  x->height = fmax(f, 0.0);
}

void SDTBouncing_setIrregularity(SDTBouncing *x, double f) {
  x->irregularity = SDT_fclip(f, 0.0, 1.0);
}

void SDTBouncing_reset(SDTBouncing *x) {
  x->targetVelocity = sqrt(2.0 * x->height * SDT_EARTH);
  x->currentVelocity = 0.0;
}

double SDTBouncing_dsp(SDTBouncing *x) {
  double v;

  v = 0.0;
  if (x->targetVelocity > SDT_MICRO) {
    x->currentVelocity += SDT_timeStep * SDT_EARTH;
    if (x->currentVelocity > x->targetVelocity) {
      v = x->targetVelocity;
      x->targetVelocity *=
          x->restitution * (1.0 - x->irregularity * SDT_frand());
      x->currentVelocity -= v + x->targetVelocity;
    }
  }
  return v;
}

int SDTBouncing_hasFinished(SDTBouncing *x) { return x->targetVelocity <= 0.0; }

//-------------------------------------------------------------------------------------//

struct SDTBreaking {
  double storedEnergy, crushingEnergy, granularity, fragmentation,
      remainingEnergy;
};

SDTBreaking *SDTBreaking_new() {
  SDTBreaking *x;

  x = (SDTBreaking *)malloc(sizeof(SDTBreaking));
  x->storedEnergy = 0.0;
  x->crushingEnergy = 0.0;
  x->granularity = 0.0;
  x->fragmentation = 0.0;
  x->remainingEnergy = 0.0;
  return x;
}

void SDTBreaking_free(SDTBreaking *x) { free(x); }

_SDT_COPY_FUNCTION(Breaking)

_SDT_HASHMAP_FUNCTIONS(Breaking)

json_value *SDTBreaking_toJSON(const SDTBreaking *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "storedEnergy",
                   json_double_new(SDTBreaking_getStoredEnergy(x)));
  json_object_push(obj, "crushingEnergy",
                   json_double_new(SDTBreaking_getCrushingEnergy(x)));
  json_object_push(obj, "granularity",
                   json_double_new(SDTBreaking_getGranularity(x)));
  json_object_push(obj, "fragmentation",
                   json_double_new(SDTBreaking_getFragmentation(x)));
  return obj;
}

SDTBreaking *SDTBreaking_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;
  SDTBreaking *y = SDTBreaking_new();
  return SDTBreaking_setParams(y, x, 0);
}

SDTBreaking *SDTBreaking_setParams(SDTBreaking *x, const json_value *j,
                                   unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_DOUBLE_FROM_JSON(Breaking, x, j, StoredEnergy, storedEnergy);
  _SDT_SET_DOUBLE_FROM_JSON(Breaking, x, j, CrushingEnergy, crushingEnergy);
  _SDT_SET_DOUBLE_FROM_JSON(Breaking, x, j, Granularity, granularity);
  _SDT_SET_DOUBLE_FROM_JSON(Breaking, x, j, Fragmentation, fragmentation);

  return x;
}

double SDTBreaking_getStoredEnergy(const SDTBreaking *x) {
  return x->storedEnergy;
}

double SDTBreaking_getCrushingEnergy(const SDTBreaking *x) {
  return x->crushingEnergy;
}

double SDTBreaking_getGranularity(const SDTBreaking *x) {
  return x->granularity;
}

double SDTBreaking_getFragmentation(const SDTBreaking *x) {
  return x->fragmentation;
}

void SDTBreaking_setStoredEnergy(SDTBreaking *x, double f) {
  x->storedEnergy = fmax(SDT_MICRO, f);
}

void SDTBreaking_setCrushingEnergy(SDTBreaking *x, double f) {
  x->crushingEnergy = fmax(SDT_MICRO, f);
}

void SDTBreaking_setGranularity(SDTBreaking *x, double f) {
  x->granularity = SDT_fclip(f, 0.0, 1.0);
}

void SDTBreaking_setFragmentation(SDTBreaking *x, double f) {
  x->fragmentation = SDT_fclip(f, 0.0, 1.0);
}

void SDTBreaking_reset(SDTBreaking *x) { x->remainingEnergy = 1.0; }

int SDTBreaking_hasFinished(SDTBreaking *x) {
  return x->remainingEnergy <= x->crushingEnergy / x->storedEnergy;
}

void SDTBreaking_dsp(SDTBreaking *x, double *outs) {
  double success, fragment, energy, size;

  energy = 0.0;
  size = 0.0;
  if (!SDTBreaking_hasFinished(x)) {
    success = x->granularity * x->remainingEnergy;
    if (SDT_frand() < success) {
      fragment = 1.0 - x->fragmentation + x->fragmentation * x->remainingEnergy;
      energy = x->crushingEnergy * x->remainingEnergy *
               SDT_fclip(SDT_expRand(1.45), UNDERSHOOT, OVERSHOOT);
      size = fmax(SDT_MICRO, fragment * (0.5 + 0.5 * SDT_frand()));
      x->remainingEnergy -= energy / x->storedEnergy;
    }
  } else {
    x->remainingEnergy = 0.0;
  }
  outs[0] = energy;
  outs[1] = size;
}

//-------------------------------------------------------------------------------------//

struct SDTCrumpling {
  double crushingEnergy, granularity, fragmentation;
};

SDTCrumpling *SDTCrumpling_new() {
  SDTCrumpling *x;

  x = (SDTCrumpling *)malloc(sizeof(SDTCrumpling));
  x->crushingEnergy = 0.0;
  x->granularity = 0.0;
  x->fragmentation = 0.0;
  return x;
}

void SDTCrumpling_free(SDTCrumpling *x) { free(x); }

_SDT_COPY_FUNCTION(Crumpling)

_SDT_HASHMAP_FUNCTIONS(Crumpling)

json_value *SDTCrumpling_toJSON(const SDTCrumpling *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "crushingEnergy",
                   json_double_new(SDTCrumpling_getCrushingEnergy(x)));
  json_object_push(obj, "granularity",
                   json_double_new(SDTCrumpling_getGranularity(x)));
  json_object_push(obj, "fragmentation",
                   json_double_new(SDTCrumpling_getFragmentation(x)));
  return obj;
}

SDTCrumpling *SDTCrumpling_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;
  SDTCrumpling *y = SDTCrumpling_new();
  return SDTCrumpling_setParams(y, x, 0);
}

SDTCrumpling *SDTCrumpling_setParams(SDTCrumpling *x, const json_value *j,
                                     unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_DOUBLE_FROM_JSON(Crumpling, x, j, CrushingEnergy, crushingEnergy);
  _SDT_SET_DOUBLE_FROM_JSON(Crumpling, x, j, Granularity, granularity);
  _SDT_SET_DOUBLE_FROM_JSON(Crumpling, x, j, Fragmentation, fragmentation);

  return x;
}

double SDTCrumpling_getCrushingEnergy(const SDTCrumpling *x) {
  return x->crushingEnergy;
}

double SDTCrumpling_getGranularity(const SDTCrumpling *x) {
  return x->granularity;
}

double SDTCrumpling_getFragmentation(const SDTCrumpling *x) {
  return x->fragmentation;
}

void SDTCrumpling_setCrushingEnergy(SDTCrumpling *x, double f) {
  x->crushingEnergy = fmax(SDT_MICRO, f);
}

void SDTCrumpling_setGranularity(SDTCrumpling *x, double f) {
  x->granularity = SDT_fclip(f, 0.0, 1.0);
}

void SDTCrumpling_setFragmentation(SDTCrumpling *x, double f) {
  x->fragmentation = SDT_fclip(f, 0.0, 1.0);
}

void SDTCrumpling_dsp(SDTCrumpling *x, double *outs) {
  double success, fragment, energy, size;

  energy = 0.0;
  size = 0.0;
  success = x->granularity;
  if (SDT_frand() < success) {
    fragment = 1.0 - x->fragmentation + x->fragmentation * SDT_frand();
    energy =
        x->crushingEnergy * SDT_fclip(SDT_expRand(1.45), UNDERSHOOT, OVERSHOOT);
    size = fmax(SDT_MICRO, fragment * (0.5 + 0.5 * SDT_frand()));
  }
  outs[0] = energy;
  outs[1] = size;
}

//-------------------------------------------------------------------------------------//

struct SDTRolling {
  double grain, depth, mass, velocity, gravity, kinetic, decay, groundTrace,
      ballFlight, damping;
};

SDTRolling *SDTRolling_new() {
  SDTRolling *x;

  x = (SDTRolling *)malloc(sizeof(SDTRolling));
  x->grain = 0.0;
  x->depth = 0.0;
  x->mass = 0.0;
  x->velocity = 0.0;
  x->gravity = 0.0;
  x->kinetic = 0.0;
  x->decay = 0.0;
  x->groundTrace = 0.0;
  x->ballFlight = 0.0;
  return x;
}
void SDTRolling_free(SDTRolling *x) { free(x); }

_SDT_COPY_FUNCTION(Rolling)

_SDT_HASHMAP_FUNCTIONS(Rolling)

double SDTRolling_getGrain(const SDTRolling *x) { return x->grain; }

double SDTRolling_getDepth(const SDTRolling *x) { return x->depth; }

double SDTRolling_getMass(const SDTRolling *x) { return x->mass; }

double SDTRolling_getVelocity(const SDTRolling *x) { return x->velocity; }

json_value *SDTRolling_toJSON(const SDTRolling *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "grain", json_double_new(SDTRolling_getGrain(x)));
  json_object_push(obj, "depth", json_double_new(SDTRolling_getDepth(x)));
  json_object_push(obj, "mass", json_double_new(SDTRolling_getMass(x)));
  json_object_push(obj, "velocity", json_double_new(SDTRolling_getVelocity(x)));
  return obj;
}

SDTRolling *SDTRolling_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;
  SDTRolling *y = SDTRolling_new();
  return SDTRolling_setParams(y, x, 0);
}

SDTRolling *SDTRolling_setParams(SDTRolling *x, const json_value *j,
                                 unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_DOUBLE_FROM_JSON(Rolling, x, j, Grain, grain);
  _SDT_SET_DOUBLE_FROM_JSON(Rolling, x, j, Depth, depth);
  _SDT_SET_DOUBLE_FROM_JSON(Rolling, x, j, Mass, mass);
  _SDT_SET_DOUBLE_FROM_JSON(Rolling, x, j, Velocity, velocity);
  return x;
}

void SDTRolling_setGrain(SDTRolling *x, double f) {
  x->grain = SDT_fclip(f, 0.0, 1.0);
  x->decay = SDT_groundDecay(x->grain, x->velocity);
}

void SDTRolling_setDepth(SDTRolling *x, double f) { x->depth = fmax(f, 0.0); }

void SDTRolling_setMass(SDTRolling *x, double f) {
  x->mass = fmax(f, 0.0);
  x->gravity = SDT_gravity(x->mass);
  x->kinetic = SDT_kinetic(x->mass, x->velocity);
}

void SDTRolling_setVelocity(SDTRolling *x, double f) {
  x->velocity = f;
  x->kinetic = SDT_kinetic(x->mass, x->velocity);
  x->decay = SDT_groundDecay(x->grain, x->velocity);
}

double SDTRolling_dsp(SDTRolling *x, double in) {
  double out, currGround, bump;

  out = -x->gravity;
  currGround = fmax(x->groundTrace - x->decay, in);
  if (currGround > x->groundTrace && !x->ballFlight && x->decay) {
    bump =
        (currGround - x->groundTrace) * x->depth * x->kinetic / sqrt(x->decay);
    x->ballFlight = 2.0 * bump;
    out += bump;
  }
  x->groundTrace = currGround;
  x->ballFlight = fmax(0.0, x->ballFlight - x->gravity);
  return out;
}

//-------------------------------------------------------------------------------------//

struct SDTScraping {
  double grain, force, velocity, decay, groundTrace;
};

SDTScraping *SDTScraping_new() {
  SDTScraping *x;

  x = (SDTScraping *)malloc(sizeof(SDTScraping));
  x->grain = 0.0;
  x->force = 0.0;
  x->velocity = 0.0;
  x->decay = 0.0;
  x->groundTrace = 0.0;
  return x;
}

void SDTScraping_free(SDTScraping *x) { free(x); }

_SDT_COPY_FUNCTION(Scraping)

_SDT_HASHMAP_FUNCTIONS(Scraping)

double SDTScraping_getGrain(const SDTScraping *x) { return x->grain; }

double SDTScraping_getForce(const SDTScraping *x) { return x->force; }

double SDTScraping_getVelocity(const SDTScraping *x) { return x->velocity; }

json_value *SDTScraping_toJSON(const SDTScraping *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "grain", json_double_new(SDTScraping_getGrain(x)));
  json_object_push(obj, "force", json_double_new(SDTScraping_getForce(x)));
  json_object_push(obj, "velocity",
                   json_double_new(SDTScraping_getVelocity(x)));
  return obj;
}

SDTScraping *SDTScraping_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;

  SDTScraping *y = SDTScraping_new();
  return SDTScraping_setParams(y, x, 0);
}

SDTScraping *SDTScraping_setParams(SDTScraping *x, const json_value *j,
                                   unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_DOUBLE_FROM_JSON(Scraping, x, j, Grain, grain);
  _SDT_SET_DOUBLE_FROM_JSON(Scraping, x, j, Force, force);
  _SDT_SET_DOUBLE_FROM_JSON(Scraping, x, j, Velocity, velocity);

  return x;
}

void SDTScraping_setGrain(SDTScraping *x, double f) {
  x->grain = SDT_fclip(f, 0.0, 1.0);
  x->decay = SDT_groundDecay(x->grain, x->velocity);
}

void SDTScraping_setForce(SDTScraping *x, double f) { x->force = fmax(f, 0.0); }

void SDTScraping_setVelocity(SDTScraping *x, double f) {
  x->velocity = f;
  x->decay = SDT_groundDecay(x->grain, x->velocity);
}

double SDTScraping_dsp(SDTScraping *x, double in) {
  double out, currGround, bump;

  out = 0.0;
  currGround = fmax(x->groundTrace - x->decay, in);
  if (currGround > x->groundTrace && x->decay) {
    bump = (currGround - x->groundTrace) / sqrt(x->decay);
    out -= x->force * x->velocity * x->velocity * bump;
  }
  x->groundTrace = currGround;
  return out;
}

/* Upstream source: src/SDTDCMotor.c */
#line 1 "src/SDTDCMotor.c"

/* Upstream source: src/SDTDCMotor.h */
#line 1 "src/SDTDCMotor.h"

/* Already included: src/SDTCommonMacros.h */

#line 1 "src/SDTDCMotor.h"


/* Already included: src/SDTJSON.h */

#line 2 "src/SDTDCMotor.h"


/** @file SDTDCMotor.h
@defgroup dcmotor SDTDCMotor.h: Electric motors
Physically informed model for the synthesis of electric motor sounds.

Electric motors exploit magnetic induction to convert electric energy
into mechanical energy. An ideal electric motor should be perfectly silent.
In practice, however, rotors are never perfectly balanced
and generate pitched tones depending on their revolutions per minute (RPM).
Moreover, contacts between parts cause friction noise.
Finally, rotation causes air movement and therefore turbulence noise,
sometimes increased by the presence of a cooling fan attached to the rotor.

The pitched tone of the rotor is obtained through additive synthesis,
summing a fixed number of harmonic partials. Frequency modulation
simulates the unevenness in the rotation caused by attached loads.
Resonances modes of the chassis are modeled through a comb filter.
Aerodynamic turbulence caused by the spinning parts is synthesized
with bandpass-filtered white noise, exactly like in the gas model.
@{
*/

#ifndef SDT_DCMOTOR_H
#define SDT_DCMOTOR_H

#ifdef __cplusplus
extern "C" {
#endif

/** @brief Opaque data structure for the electric motor synthesis model. */
typedef struct SDTDCMotor SDTDCMotor;

#define SDT_DCMOTOR_MAXSIZE_DEFAULT 48000

/** @brief Object constructor.
@param[in] maxSize Buffer length of the internal comb filter, in samples
@return Pointer to the new instance */
extern SDTDCMotor *SDTDCMotor_new(long maxSize);

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTDCMotor_free(SDTDCMotor *x);

/** @brief Deep-copies an electric motor synthesis model.
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTDCMotor *SDTDCMotor_copy(SDTDCMotor *dest, const SDTDCMotor *src,
                                   unsigned char unsafe);

/** @brief Update inner filters. Call this function whenever you change the SDT
sample rate or one or more frequency parameters of this structure
@param[in] x Pointer to the instance to update */
extern void SDTDCMotor_update(SDTDCMotor *x);

/** @brief Registers an electric motor synthesis model into the electric motor
synthesis models list with a unique ID.
@param[in] x DCMotor instance to register
@param[in] key Unique ID assigned to the electric motor synthesis model instance
@return Zero on success, otherwise one */
extern int SDT_registerDCMotor(SDTDCMotor *x, const char *key);

/** @brief Queries the electric motor synthesis models list by its unique ID.
If an electric motor synthesis model with the ID is present, a pointer to the
electric motor synthesis model is returned. Otherwise, a NULL pointer is
returned.
@param[in] key Unique ID assigned to the electric motor synthesis model instance
@return DCMotor instance pointer */
extern SDTDCMotor *SDT_getDCMotor(const char *key);

/** @brief Unregisters an electric motor synthesis model from the electric motor
synthesis models list. If an electric motor synthesis model with the given ID is
present, it is unregistered from the list.
@param[in] key Unique ID of the electric motor synthesis model instance to
unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterDCMotor(const char *key);

/** @brief Gets the buffer length of the internal comb filter.
@return Buffer length of the internal comb filter, in samples */
extern long SDTDCMotor_getMaxSize(const SDTDCMotor *x);

/** @brief Gets the Revolutions Per Minute (RPM) of the engine rotor.
@return Engine RPM */
extern double SDTDCMotor_getRpm(const SDTDCMotor *x);

/** @brief Gets the mechanical stress on the rotor.
@return Engine load */
extern double SDTDCMotor_getLoad(const SDTDCMotor *x);

/** @brief Gets the number of coils on the rotor.
@return Number of coils on the rotor */
extern long SDTDCMotor_getCoils(const SDTDCMotor *x);

/** @brief Gets the size of the chassis.
@return Chassis length, in m */
extern double SDTDCMotor_getSize(const SDTDCMotor *x);

/** @brief Sets the amount of resonance caused by the chassis.
@return Chassis resonance */
extern double SDTDCMotor_getReson(const SDTDCMotor *x);

/** @brief Gets the gear ratio of the engine.
@return Gear ratio */
extern double SDTDCMotor_getGearRatio(const SDTDCMotor *x);

/** @brief Gets the harshness of the engine sound.
@return Harshness */
extern double SDTDCMotor_getHarshness(const SDTDCMotor *x);

/** @brief Gets the sound volume coming from the rotor.
@return Rotor gain */
extern double SDTDCMotor_getRotorGain(const SDTDCMotor *x);

/** @brief Gets the sound volume coming from the gears.
@return Gear gain */
extern double SDTDCMotor_getGearGain(const SDTDCMotor *x);

/** @brief Gets the sound volume coming from the commutator ring and brushes.
@return Brush gain */
extern double SDTDCMotor_getBrushGain(const SDTDCMotor *x);

/** @brief Gets the sound volume of the air turbulence caused by rotation.
@return Air gain */
extern double SDTDCMotor_getAirGain(const SDTDCMotor *x);

/** @brief Represent an electric motor synthesis model as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTDCMotor_toJSON(const SDTDCMotor *x);

/** @brief Initialize an electric motor synthesis model from a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern SDTDCMotor *SDTDCMotor_fromJSON(const json_value *x);

/** @brief Set parameters of an electric motor synthesis model from a JSON
object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTDCMotor *SDTDCMotor_setParams(SDTDCMotor *x, const json_value *j,
                                        unsigned char unsafe);

/** @brief Sets the filter coefficients. Call this function whenever the sample
rate changes
@param[in] x Pointer to the instance to update */
extern void SDTDCMotor_update(SDTDCMotor *x);

/** @brief Sets the buffer length of the internal comb filter.
This function allocates memory and should not be called inside a DSP cycle.
@param[in] f Buffer length of the internal comb filter, in samples */
extern void SDTDCMotor_setMaxSize(SDTDCMotor *x, long f);

/** @brief Sets the Revolutions Per Minute (RPM) of the engine rotor.
@param[in] f Engine RPM */
extern void SDTDCMotor_setRpm(SDTDCMotor *x, double f);

/** @brief Sets the mechanical stress on the rotor.
@param[in] f Engine load [0, 1] */
extern void SDTDCMotor_setLoad(SDTDCMotor *x, double f);

/** @brief Sets the number of coils on the rotor.
@param[in] l Number of coils on the rotor */
extern void SDTDCMotor_setCoils(SDTDCMotor *x, long l);

/** @brief Sets the size of the chassis.
The maximum chassis size depends on the buffer length defined at construction
time and on the current sampling rate.
@param[in] f Chassis length, in m */
extern void SDTDCMotor_setSize(SDTDCMotor *x, double f);

/** @brief Sets the amount of resonance caused by the chassis.
@param[in] f Chassis resonance [0, 1] */
extern void SDTDCMotor_setReson(SDTDCMotor *x, double f);

/** @brief Sets the gear ratio of the engine.
@param[in] f Gear ratio */
extern void SDTDCMotor_setGearRatio(SDTDCMotor *x, double f);

/** @brief Sets the harshness of the engine sound.
@param[in] f Harshness [0, 1] */
extern void SDTDCMotor_setHarshness(SDTDCMotor *x, double f);

/** @brief Sets the sound volume coming from the rotor.
@param[in] f Rotor gain [0, 1] */
extern void SDTDCMotor_setRotorGain(SDTDCMotor *x, double f);

/** @brief Sets the sound volume coming from the gears.
@param[in] f Gear gain [0, 1] */
extern void SDTDCMotor_setGearGain(SDTDCMotor *x, double f);

/** @brief Sets the sound volume coming from the commutator ring and brushes.
@param[in] f Brush gain [0, 1] */
extern void SDTDCMotor_setBrushGain(SDTDCMotor *x, double f);

/** @brief Sets the sound volume of the air turbulence caused by rotation.
@param[in] f Air gain [0, 1] */
extern void SDTDCMotor_setAirGain(SDTDCMotor *x, double f);

/** @brief Signal processing routine.
Call this function at sample rate to synthesize an electric motor sound.
@return Computed audio sample */
extern double SDTDCMotor_dsp(SDTDCMotor *x);

#ifdef __cplusplus
};
#endif

#endif

/** @} */
#line 1 "src/SDTDCMotor.c"


#include <math.h>
#include <stdlib.h>

/* Already included: src/SDTCommon.h */

#line 6 "src/SDTDCMotor.c"


/* Already included: src/SDTFilters.h */

#line 7 "src/SDTDCMotor.c"


/* Upstream source: src/SDTOscillators.h */
#line 1 "src/SDTOscillators.h"
/** @file SDTOscillators.h
@defgroup oscillators SDTOscillators.h: Oscillators
Simple, commonly used sound generators.
@{ */

#ifndef SDT_OSCILLATORS_H
#define SDT_OSCILLATORS_H

#ifdef __cplusplus
extern "C" {
#endif

/** @brief Opaque data structure for a pink noise generator */
typedef struct SDTPinkNoise SDTPinkNoise;

/** @brief Object constructor.
@param[in] nOctaves N. of octave bands for the pink noise generator.
@return Pointer to the new instance */
extern SDTPinkNoise *SDTPinkNoise_new(int nOctaves);

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTPinkNoise_free(SDTPinkNoise *x);

/** @brief Signal processing routine.
Call this function at sample rate to generate pink noise */
extern double SDTPinkNoise_dsp(SDTPinkNoise *x);

/** @brief Signal processing routine.
Call this function at sample rate to generate white noise */
extern double SDT_whiteNoise();

/** @} */

#ifdef __cplusplus
};
#endif

#endif

#line 8 "src/SDTDCMotor.c"


/* Already included: src/SDTStructs.h */

#line 9 "src/SDTDCMotor.c"


struct SDTDCMotor {
  SDTComb *chassis;
  SDTTwoPoles *brushFilter, *airFilter;
  double rpm, load, size, reson, gearRatio, harshness, rotorGain, gearGain,
      brushGain, airGain, revPhase, rotorPhase, gearPhase;
  long coils;
};

SDTDCMotor *SDTDCMotor_new(long maxSize) {
  SDTDCMotor *x;

  x = (SDTDCMotor *)malloc(sizeof(SDTDCMotor));
  x->chassis = SDTComb_new(maxSize, maxSize);
  x->brushFilter = SDTTwoPoles_new();
  x->airFilter = SDTTwoPoles_new();
  x->revPhase = 0.0;
  x->rotorPhase = 0.0;
  x->gearPhase = 0.0;
  x->rpm = 0.0;
  x->load = 0.0;
  x->coils = 2;
  x->size = 0.2;
  x->reson = 0.8;
  x->gearRatio = 1.0;
  x->harshness = 0.5;
  x->rotorGain = 0.5;
  x->gearGain = 0.3;
  x->brushGain = 0.2;
  return x;
}

void SDTDCMotor_free(SDTDCMotor *x) {
  SDTComb_free(x->chassis);
  SDTTwoPoles_free(x->brushFilter);
  SDTTwoPoles_free(x->airFilter);
  free(x);
}

void SDTDCMotor_setMaxSize(SDTDCMotor *x, long f) {
  SDTComb_free(x->chassis);
  x->chassis = SDTComb_new(f, f);
}

_SDT_COPY_FUNCTION(DCMotor)

_SDT_HASHMAP_FUNCTIONS(DCMotor)

json_value *SDTDCMotor_toJSON(const SDTDCMotor *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "maxSize", json_integer_new(SDTDCMotor_getMaxSize(x)));
  json_object_push(obj, "coils", json_integer_new(SDTDCMotor_getCoils(x)));
  json_object_push(obj, "rpm", json_double_new(SDTDCMotor_getRpm(x)));
  json_object_push(obj, "load", json_double_new(SDTDCMotor_getLoad(x)));
  json_object_push(obj, "size", json_double_new(SDTDCMotor_getSize(x)));
  json_object_push(obj, "reson", json_double_new(SDTDCMotor_getReson(x)));
  json_object_push(obj, "gearRatio",
                   json_double_new(SDTDCMotor_getGearRatio(x)));
  json_object_push(obj, "harshness",
                   json_double_new(SDTDCMotor_getHarshness(x)));
  json_object_push(obj, "rotorGain",
                   json_double_new(SDTDCMotor_getRotorGain(x)));
  json_object_push(obj, "gearGain", json_double_new(SDTDCMotor_getGearGain(x)));
  json_object_push(obj, "brushGain",
                   json_double_new(SDTDCMotor_getBrushGain(x)));
  json_object_push(obj, "airGain", json_double_new(SDTDCMotor_getAirGain(x)));
  return obj;
}

SDTDCMotor *SDTDCMotor_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;

  unsigned int maxSize = SDT_DCMOTOR_MAXSIZE_DEFAULT;
  _SDT_GET_PARAM_FROM_JSON(maxSize, x, maxSize, integer);

  SDTDCMotor *y = SDTDCMotor_new(maxSize);
  return SDTDCMotor_setParams(y, x, 0);
}

SDTDCMotor *SDTDCMotor_setParams(SDTDCMotor *x, const json_value *j,
                                 unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_UNSAFE_PARAM_FROM_JSON(DCMotor, x, j, MaxSize, maxSize, integer,
                                  unsafe);

  _SDT_SET_PARAM_FROM_JSON(DCMotor, x, j, Coils, coils, integer);

  _SDT_SET_DOUBLE_FROM_JSON(DCMotor, x, j, Rpm, rpm);
  _SDT_SET_DOUBLE_FROM_JSON(DCMotor, x, j, Load, load);
  _SDT_SET_DOUBLE_FROM_JSON(DCMotor, x, j, Size, size);
  _SDT_SET_DOUBLE_FROM_JSON(DCMotor, x, j, Reson, reson);
  _SDT_SET_DOUBLE_FROM_JSON(DCMotor, x, j, GearRatio, gearRatio);
  _SDT_SET_DOUBLE_FROM_JSON(DCMotor, x, j, Harshness, harshness);
  _SDT_SET_DOUBLE_FROM_JSON(DCMotor, x, j, RotorGain, rotorGain);
  _SDT_SET_DOUBLE_FROM_JSON(DCMotor, x, j, GearGain, gearGain);
  _SDT_SET_DOUBLE_FROM_JSON(DCMotor, x, j, BrushGain, brushGain);
  _SDT_SET_DOUBLE_FROM_JSON(DCMotor, x, j, AirGain, airGain);

  return x;
}

long SDTDCMotor_getMaxSize(const SDTDCMotor *x) {
  return SDTComb_getMaxXDelay(x->chassis);
}

double SDTDCMotor_getRpm(const SDTDCMotor *x) { return x->rpm; }

double SDTDCMotor_getLoad(const SDTDCMotor *x) { return x->load; }

long SDTDCMotor_getCoils(const SDTDCMotor *x) { return x->coils; }

double SDTDCMotor_getSize(const SDTDCMotor *x) { return x->size; }

double SDTDCMotor_getReson(const SDTDCMotor *x) { return x->reson; }

double SDTDCMotor_getGearRatio(const SDTDCMotor *x) { return x->gearRatio; }

double SDTDCMotor_getHarshness(const SDTDCMotor *x) { return x->harshness; }

double SDTDCMotor_getRotorGain(const SDTDCMotor *x) { return x->rotorGain; }

double SDTDCMotor_getGearGain(const SDTDCMotor *x) { return x->gearGain; }

double SDTDCMotor_getBrushGain(const SDTDCMotor *x) { return x->brushGain; }

double SDTDCMotor_getAirGain(const SDTDCMotor *x) { return x->airGain; }

void SDTDCMotor_update(SDTDCMotor *x) {
  SDTComb_setYGain(x->chassis, x->reson);
  SDTComb_setYDelay(x->chassis, SDT_samplesInAir(x->size));
  SDTTwoPoles_resonant(x->brushFilter, 4000.0, 1.0);
  SDTTwoPoles_resonant(x->airFilter, 800.0, 1.0);
}

void SDTDCMotor_setRpm(SDTDCMotor *x, double f) { x->rpm = fmax(0.0, f); }

void SDTDCMotor_setLoad(SDTDCMotor *x, double f) {
  x->load = SDT_fclip(f, 0.0, 1.0);
}

void SDTDCMotor_setCoils(SDTDCMotor *x, long l) { x->coils = l > 2 ? l : 2; }

void SDTDCMotor_setSize(SDTDCMotor *x, double f) {
  x->size = fmax(f, 0.0);
  SDTComb_setYDelay(x->chassis, SDT_samplesInAir(x->size));
}

void SDTDCMotor_setReson(SDTDCMotor *x, double f) {
  x->reson = SDT_fclip(f, 0.0, 1.0);
  SDTComb_setYGain(x->chassis, x->reson);
}

void SDTDCMotor_setGearRatio(SDTDCMotor *x, double f) {
  x->gearRatio = fmax(f, 0.0);
}

void SDTDCMotor_setHarshness(SDTDCMotor *x, double f) {
  x->harshness = SDT_fclip(f, 0.0, 1.0);
}

void SDTDCMotor_setRotorGain(SDTDCMotor *x, double f) {
  x->rotorGain = SDT_fclip(f, 0.0, 1.0);
}

void SDTDCMotor_setGearGain(SDTDCMotor *x, double f) {
  x->gearGain = SDT_fclip(f, 0.0, 1.0);
}

void SDTDCMotor_setBrushGain(SDTDCMotor *x, double f) {
  x->brushGain = SDT_fclip(f, 0.0, 1.0);
}

void SDTDCMotor_setAirGain(SDTDCMotor *x, double f) {
  x->airGain = SDT_fclip(f, 0.0, 1.0);
}

double SDTDCMotor_dsp(SDTDCMotor *x) {
  double revStep, rotorStep, gearStep, rotor, gears, brushes, air, partPhase,
      partGain, totGain, outGain;
  int i;

  revStep = SDT_timeStep * x->rpm / 60.0;
  x->revPhase += revStep;
  x->revPhase -= (int)x->revPhase;
  rotorStep =
      revStep * x->coils * (1.0 + x->load * cos(SDT_TWOPI * x->revPhase));
  x->rotorPhase += rotorStep;
  x->rotorPhase -= (int)x->rotorPhase;
  gearStep = rotorStep * x->gearRatio;
  x->gearPhase += gearStep;
  x->gearPhase -= (int)x->gearPhase;
  rotor = 0.0;
  gears = 0.0;
  totGain = 0.0;
  for (i = 0; i < 16; i++) {
    partPhase = SDT_TWOPI * (i + 1);
    partGain = exp(-(1.0 - x->harshness) * i);
    if (rotorStep * partPhase < SDT_PI)
      rotor += cos(x->rotorPhase * partPhase) * partGain;
    if (gearStep * partPhase < SDT_PI)
      gears += cos(x->gearPhase * partPhase) * partGain;
    totGain += partGain;
  }
  rotor /= totGain;
  gears /= totGain;
  brushes = SDTTwoPoles_dsp(x->brushFilter, rotor * SDT_whiteNoise());
  air = SDTTwoPoles_dsp(x->airFilter, SDT_whiteNoise());
  rotor *= x->rotorGain;
  gears *= x->gearGain;
  brushes *= x->brushGain;
  air *= x->airGain;
  outGain = (1.0 - x->reson) *
            SDT_fclip(0.005 * rotorStep * SDT_sampleRate, 0.0, 1.0);
  return outGain * (SDTComb_dsp(x->chassis, rotor + gears + brushes) + air);
}

/* Upstream source: src/SDTDemix.c */
#line 1 "src/SDTDemix.c"

/* Upstream source: src/SDTDemix.h */
#line 1 "src/SDTDemix.h"

/* Already included: src/SDTCommonMacros.h */

#line 1 "src/SDTDemix.h"


/* Already included: src/SDTJSON.h */

#line 2 "src/SDTDemix.h"


/** @file SDTDemix.h
@defgroup demix SDTDemix.h: Transient/tonal/residual components separator
This algorithm looks for vertical and horizontal structures in the spectrogram
to separate an arbitrary audio signal into its percussive (transients), harmonic
(sustained tones) and residual (noise) components. It is based on a technique
called structure tensor, frequently used in image processing for edge and corner
detection or to estimate the orientation of an object.

The structure tensor can be thought as a smoothed gradient
of the spectrogram, which describes the consistency and direction of changes in
the energy content of each bin. The anisotropy (consistency) and direction
descriptors extracted from the structure tensor are used to classify the
spectrogram bins into three categories: Bins which do not exhibit a particular
gradient direction (low anisotropy) become part of the residual, noisy
component; Bins which tend to have a vertical orientation (high anisotropy, high
direction) are included in the percussive component; Bins with a mostly
horizontal orientation (high anisotropy, low direction) fall into the harmonic
component.

This percussive/harmonic/residual separation is suitable to separate attacks,
decays and noise from a musical signal, or to isolate myoelastic (percussive),
phonatory (harmonic) and turbulent (noisy) activities from a vocal signal. In
particular, the algorithm can be used as a preprocessing step to improve the
results of the myoelastic detector, pitch tracker and spectral moments extractor
present in the analysis part of the Sound Design Toolkit.
@{
*/

#ifndef SDT_DEMIX_H
#define SDT_DEMIX_H

#ifdef __cplusplus
extern "C" {
#endif

/** @brief Opaque data structure for the percussive/harmonic/residual components
 * separator. */
typedef struct SDTDemix SDTDemix;

#define SDT_DEMIX_SIZE_DEFAULT 1024
#define SDT_DEMIX_RADIUS_DEFAULT 4

/** @brief Object constructor.
@param[in] size Analysis window length, in samples
@param[in] radius Smoothing kernel radius, in samples
@return Pointer to the new instance */
extern SDTDemix *SDTDemix_new(int size, int radius);

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTDemix_free(SDTDemix *x);

/** @brief Deep-copies a demixer
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTDemix *SDTDemix_copy(SDTDemix *dest, const SDTDemix *src,
                               unsigned char unsafe);

/** @brief Registers a demixer into the demixers list with
a unique ID.
@param[in] x Demix process instance to register
@param[in] key Unique ID assigned to the demixer instance
@return Zero on success, otherwise one */
extern int SDT_registerDemix(SDTDemix *x, const char *key);

/** @brief Queries the demixers list by its unique ID.
If a demixer with the ID is present, a pointer to the demixer is returned.
Otherwise, a NULL pointer is returned.
@param[in] key Unique ID assigned to the demixer instance
@return Demix process instance pointer */
extern SDTDemix *SDT_getDemix(const char *key);

/** @brief Unregisters a demixer from the demixers list. If a demixer with the
given ID is present, it is unregistered from the list.
@param[in] key Unique ID of the demixer instance to unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterDemix(const char *key);

/** @brief Gets the analysis window length.
@param[in] x Pointer to the instance
@return Analysis window length, in samples */
extern int SDTDemix_getSize(const SDTDemix *x);

/** @brief Gets the smoothing kernel radius.
@param[in] x Pointer to the instance
@return Smoothing kernel radius, in samples */
extern int SDTDemix_getRadius(const SDTDemix *x);

/** @brief Gets the window overlapping factor.
@param[in] x Pointer to the instance
@return Window overlapping factor */
extern double SDTDemix_getOverlap(const SDTDemix *x);

/** @brief Gets the noise threshold.
@param[in] x Pointer to the instance
@return Amount of signal falling into the residual category */
extern double SDTDemix_getNoiseThreshold(const SDTDemix *x);

/** @brief Gets the tonal threshold.
@param[in] x Pointer to the instance
@return Amount of non-residual falling into the tonal category */
extern double SDTDemix_getTonalThreshold(const SDTDemix *x);

/** @brief Represent a demixer as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTDemix_toJSON(const SDTDemix *x);

/** @brief Initialize a demixer from a JSON object.
@param[in] x JSON object
@return Pointer to the instance */
extern SDTDemix *SDTDemix_fromJSON(const json_value *x);

/** @brief Set parameters of a demixer from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTDemix *SDTDemix_setParams(SDTDemix *x, const json_value *j,
                                    unsigned char unsafe);

/** @brief Sets the analysis window length.
@param[in] f Analysis window length, in samples */
extern void SDTDemix_setSize(SDTDemix *x, int f);

/** @brief Sets the smoothing kernel radius.
@param[in] f Smoothing kernel radius, in samples */
extern void SDTDemix_setRadius(SDTDemix *x, int f);

/** @brief Sets the window overlapping factor.
@param[in] f Window overlapping factor */
extern void SDTDemix_setOverlap(SDTDemix *x, double f);

/** @brief Sets the noise threshold.
@param[in] f Amount of signal falling into the residual category */
extern void SDTDemix_setNoiseThreshold(SDTDemix *x, double f);

/** @brief Sets the tonal threshold.
@param[in] f Amount of non-residual falling into the tonal category */
extern void SDTDemix_setTonalThreshold(SDTDemix *x, double f);

/** @brief Signal processing routine.
Call this function at sample rate to separate an arbitrary signal into its
percussive/harmonic/residual components
@param[out] outs Pointer to a 3-elements output array. outs[0] is the percussive
component, outs[1] is the harmonic component and outs[2] is the residual.
@param[in] in Input sample */
extern void SDTDemix_dsp(SDTDemix *x, double *outs, double in);

#ifdef __cplusplus
};
#endif

#endif

/** @} */
#line 1 "src/SDTDemix.c"

#include <math.h>

/* Already included: src/SDTCommon.h */

#line 3 "src/SDTDemix.c"


/* Already included: src/SDTComplex.h */

#line 4 "src/SDTDemix.c"


/* Already included: src/SDTFFT.h */

#line 5 "src/SDTDemix.c"


/* Already included: src/SDTStructs.h */

#line 6 "src/SDTDemix.c"


struct SDTDemix {
  double *kernel, *in, *win, *inFrame, **mag, *diffX, *diffY, **rowXX, **rowXY,
      **rowYY, *percFrame, *harmFrame, *restFrame, *percOut, *harmOut, *restOut,
      gammaIso, gammaDir, norm;
  SDTComplex **inFFT, *percFFT, *harmFFT, *restFFT;
  SDTFFT *fftPlan;
  int size, fftSize, hopSize, radius, width, center, bufCount, hopCount,
      magCount, rowCount, fftCount;
};

SDTDemix *SDTDemix_new(int size, int radius) {
  SDTDemix *x;
  int i, fftSize, hopSize, width, center;

  fftSize = size / 2 + 1;
  hopSize = size / 4;
  width = 2 * radius + 1;
  center = radius + 2;

  x = (SDTDemix *)calloc(1, sizeof(SDTDemix));
  x->kernel = (double *)calloc(width, sizeof(double));
  x->in = (double *)calloc(size, sizeof(double));
  x->win = (double *)calloc(size, sizeof(double));
  x->inFrame = (double *)calloc(size, sizeof(double));
  x->mag = (double **)calloc(3, sizeof(double *));
  for (i = 0; i < 3; i++) {
    x->mag[i] = (double *)calloc(fftSize + 2, sizeof(double));
  }
  x->diffX = (double *)calloc(fftSize + 8, sizeof(double));
  x->diffY = (double *)calloc(fftSize + 8, sizeof(double));
  x->rowXX = (double **)calloc(width, sizeof(double *));
  x->rowXY = (double **)calloc(width, sizeof(double *));
  x->rowYY = (double **)calloc(width, sizeof(double *));
  for (i = 0; i < width; i++) {
    x->rowXX[i] = (double *)calloc(fftSize, sizeof(double));
    x->rowXY[i] = (double *)calloc(fftSize, sizeof(double));
    x->rowYY[i] = (double *)calloc(fftSize, sizeof(double));
  }
  x->inFFT = (SDTComplex **)calloc(center, sizeof(SDTComplex *));
  for (i = 0; i < center; i++) {
    x->inFFT[i] = (SDTComplex *)calloc(fftSize, sizeof(SDTComplex));
  }
  x->percFFT = (SDTComplex *)calloc(fftSize, sizeof(SDTComplex));
  x->harmFFT = (SDTComplex *)calloc(fftSize, sizeof(SDTComplex));
  x->restFFT = (SDTComplex *)calloc(fftSize, sizeof(SDTComplex));
  x->percFrame = (double *)calloc(size, sizeof(double));
  x->harmFrame = (double *)calloc(size, sizeof(double));
  x->restFrame = (double *)calloc(size, sizeof(double));
  x->percOut = (double *)calloc(size, sizeof(double));
  x->harmOut = (double *)calloc(size, sizeof(double));
  x->restOut = (double *)calloc(size, sizeof(double));
  x->fftPlan = SDTFFT_new(fftSize - 1);

  SDT_gaussian1D(x->kernel, 0.5, width);
  for (i = 0; i < size; i++) {
    x->win[i] = 1.0 - cos(SDT_TWOPI * i / size);
  }

  x->norm = (double)hopSize / (double)(size * size);
  x->size = size;
  x->fftSize = fftSize;
  x->hopSize = hopSize;
  x->radius = radius;
  x->width = width;
  x->center = center;

  return x;
}

void SDTDemix_free(SDTDemix *x) {
  int i;

  free(x->kernel);
  free(x->in);
  free(x->win);
  free(x->inFrame);
  for (i = 0; i < 3; i++) {
    free(x->mag[i]);
  }
  free(x->mag);
  free(x->diffX);
  free(x->diffY);
  for (i = 0; i < x->width; i++) {
    free(x->rowXX[i]);
    free(x->rowXY[i]);
    free(x->rowYY[i]);
  }
  free(x->rowXX);
  free(x->rowXY);
  free(x->rowYY);
  for (i = 0; i < x->center; i++) {
    free(x->inFFT[i]);
  }
  free(x->inFFT);
  free(x->percFFT);
  free(x->harmFFT);
  free(x->restFFT);
  free(x->percFrame);
  free(x->harmFrame);
  free(x->restFrame);
  free(x->percOut);
  free(x->harmOut);
  free(x->restOut);
  SDTFFT_free(x->fftPlan);
  free(x);
}

void SDTDemix_setSize(SDTDemix *x, int f) {
  free(x->in);
  free(x->win);
  free(x->inFrame);

  x->in = (double *)calloc(f, sizeof(double));
  x->win = (double *)calloc(f, sizeof(double));
  x->inFrame = (double *)calloc(f, sizeof(double));

  int fftSize = f / 2 + 1;
  free(x->diffX);
  free(x->diffY);
  free(x->percFFT);
  free(x->harmFFT);
  free(x->restFFT);
  free(x->percFrame);
  free(x->harmFrame);
  free(x->restFrame);
  free(x->percOut);
  free(x->harmOut);
  free(x->restOut);
  SDTFFT_free(x->fftPlan);

  x->diffX = (double *)calloc(fftSize + 8, sizeof(double));
  x->diffY = (double *)calloc(fftSize + 8, sizeof(double));
  x->percFFT = (SDTComplex *)calloc(fftSize, sizeof(SDTComplex));
  x->harmFFT = (SDTComplex *)calloc(fftSize, sizeof(SDTComplex));
  x->restFFT = (SDTComplex *)calloc(fftSize, sizeof(SDTComplex));
  x->percFrame = (double *)calloc(f, sizeof(double));
  x->harmFrame = (double *)calloc(f, sizeof(double));
  x->restFrame = (double *)calloc(f, sizeof(double));
  x->percOut = (double *)calloc(f, sizeof(double));
  x->harmOut = (double *)calloc(f, sizeof(double));
  x->restOut = (double *)calloc(f, sizeof(double));
  x->fftPlan = SDTFFT_new(fftSize - 1);
  for (unsigned int i = 0; i < 3; i++) {
    free(x->mag[i]);
    x->mag[i] = (double *)calloc(fftSize + 2, sizeof(double));
  }
  for (unsigned int i = 0; i < x->width; i++) {
    free(x->rowXX[i]);
    x->rowXX[i] = (double *)calloc(fftSize, sizeof(double));
    free(x->rowXY[i]);
    x->rowXY[i] = (double *)calloc(fftSize, sizeof(double));
    free(x->rowYY[i]);
    x->rowYY[i] = (double *)calloc(fftSize, sizeof(double));
  }
  for (unsigned int i = 0; i < x->center; i++) {
    free(x->inFFT[i]);
    x->inFFT[i] = (SDTComplex *)calloc(fftSize, sizeof(SDTComplex));
  }
  for (unsigned int i = 0; i < f; i++) x->win[i] = 1.0 - cos(SDT_TWOPI * i / f);

  int hopSize = f / 4;
  x->norm = (double)hopSize / (double)(f * f);
  x->size = f;
  x->fftSize = fftSize;
  x->hopSize = hopSize;
}

void SDTDemix_setRadius(SDTDemix *x, int f) {
  int width = 2 * f + 1;
  int center = f + 2;

  free(x->kernel);
  for (unsigned int i = 0; i < x->width; i++) {
    free(x->rowXX[i]);
    free(x->rowXY[i]);
    free(x->rowYY[i]);
  }
  for (unsigned int i = 0; i < x->center; i++) free(x->inFFT[i]);
  free(x->rowXX);
  free(x->rowXY);
  free(x->rowYY);
  free(x->inFFT);

  x->kernel = (double *)calloc(width, sizeof(double));
  x->rowXX = (double **)calloc(width, sizeof(double *));
  x->rowXY = (double **)calloc(width, sizeof(double *));
  x->rowYY = (double **)calloc(width, sizeof(double *));
  for (unsigned int i = 0; i < width; i++) {
    x->rowXX[i] = (double *)calloc(x->fftSize, sizeof(double));
    x->rowXY[i] = (double *)calloc(x->fftSize, sizeof(double));
    x->rowYY[i] = (double *)calloc(x->fftSize, sizeof(double));
  }
  x->inFFT = (SDTComplex **)calloc(center, sizeof(SDTComplex *));
  for (unsigned int i = 0; i < center; i++)
    x->inFFT[i] = (SDTComplex *)calloc(x->fftSize, sizeof(SDTComplex));
  SDT_gaussian1D(x->kernel, 0.5, width);

  x->radius = f;
  x->width = width;
  x->center = center;
}

_SDT_COPY_FUNCTION(Demix)

_SDT_HASHMAP_FUNCTIONS(Demix)

json_value *SDTDemix_toJSON(const SDTDemix *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "size", json_integer_new(SDTDemix_getSize(x)));
  json_object_push(obj, "radius", json_integer_new(SDTDemix_getRadius(x)));
  json_object_push(obj, "overlap", json_double_new(SDTDemix_getOverlap(x)));
  json_object_push(obj, "noiseThreshold",
                   json_double_new(SDTDemix_getNoiseThreshold(x)));
  json_object_push(obj, "tonalThreshold",
                   json_double_new(SDTDemix_getTonalThreshold(x)));
  return obj;
}

SDTDemix *SDTDemix_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;

  unsigned int size = SDT_DEMIX_SIZE_DEFAULT;
  _SDT_GET_PARAM_FROM_JSON(size, x, size, integer);
  unsigned int radius = SDT_DEMIX_RADIUS_DEFAULT;
  _SDT_GET_PARAM_FROM_JSON(radius, x, radius, integer);

  SDTDemix *y = SDTDemix_new(size, radius);
  return SDTDemix_setParams(y, x, 0);
}

SDTDemix *SDTDemix_setParams(SDTDemix *x, const json_value *j,
                             unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_UNSAFE_PARAM_FROM_JSON(Demix, x, j, Size, size, integer, unsafe);
  _SDT_SET_UNSAFE_PARAM_FROM_JSON(Demix, x, j, Radius, radius, integer, unsafe);

  _SDT_SET_DOUBLE_FROM_JSON(Demix, x, j, Overlap, overlap);
  _SDT_SET_DOUBLE_FROM_JSON(Demix, x, j, NoiseThreshold, noiseThreshold);
  _SDT_SET_DOUBLE_FROM_JSON(Demix, x, j, TonalThreshold, tonalThreshold);

  return x;
}

int SDTDemix_getSize(const SDTDemix *x) { return x->size; }

int SDTDemix_getRadius(const SDTDemix *x) { return x->radius; }

double SDTDemix_getOverlap(const SDTDemix *x) {
  return 1 - ((double)x->hopSize) / x->size;
}

double SDTDemix_getNoiseThreshold(const SDTDemix *x) {
  if (!isfinite(x->gammaIso)) return 1;
  if (x->gammaIso <= 0) return 0;
  return exp2(-1 / x->gammaIso);
}

double SDTDemix_getTonalThreshold(const SDTDemix *x) {
  if (!isfinite(x->gammaDir)) return 1;
  if (x->gammaDir <= 0) return 0;
  return exp2(-1 / x->gammaDir);
}

void SDTDemix_setOverlap(SDTDemix *x, double f) {
  x->hopSize = SDT_clip((1.0 - f) * x->size, 1, x->size / 2);
  x->norm = (double)x->hopSize / (double)(x->size * x->size);
}

void SDTDemix_setNoiseThreshold(SDTDemix *x, double f) {
  if (f <= 0.0)
    x->gammaIso = 0.0;
  else if (f >= 1.0)
    x->gammaIso = INFINITY;
  else
    x->gammaIso = log(0.5) / log(f);
}

void SDTDemix_setTonalThreshold(SDTDemix *x, double f) {
  if (f <= 0.0)
    x->gammaDir = 0.0;
  else if (f >= 1.0)
    x->gammaDir = INFINITY;
  else
    x->gammaDir = log(0.5) / log(f);
}

void SDTDemix_dsp(SDTDemix *x, double *outs, double in) {
  double *mag0, *mag1, *mag2, *xx, *xy, *yy, a00, a01, a11, trc, det, d, l, m,
      anisotropy, direction, perc, harm, rest, tot;
  SDTComplex *fft0, *fftC;
  int i, j, k;

  x->in[x->bufCount] = in;
  x->bufCount = (x->bufCount + 1) % x->size;
  x->hopCount = (x->hopCount + 1) % x->hopSize;
  if (x->hopCount == 0) {
    // rotate frames
    mag0 = x->mag[x->magCount];
    mag2 = x->mag[(x->magCount + 1) % 3];
    mag1 = x->mag[(x->magCount + 2) % 3];
    xx = x->rowXX[x->rowCount];
    xy = x->rowXY[x->rowCount];
    yy = x->rowYY[x->rowCount];
    fft0 = x->inFFT[x->fftCount];
    fftC = x->inFFT[(x->fftCount + 1) % x->center];
    x->magCount = (x->magCount + 1) % 3;
    x->rowCount = (x->rowCount + 1) % x->width;
    x->fftCount = (x->fftCount + 1) % x->center;

    // framing, windowing, FFT
    for (i = 0; i < x->size; i++) {
      j = (x->bufCount + i) % x->size;
      x->inFrame[i] = x->in[j] * x->win[i];
    }
    SDTFFT_fftr(x->fftPlan, x->inFrame, fft0);

    // log magnitude spectogram
    for (i = 0; i < x->fftSize; i++) {
      mag0[i + 1] =
          10.0 *
          log10(sqrt(fft0[i].r * fft0[i].r + fft0[i].i * fft0[i].i) + 1.0);
    }

    // spectrogram central differences (forward/backward diff on first/last
    // sample)
    for (i = 0; i < x->fftSize; i++) {
      x->diffX[i + x->radius] = 0.5 * (mag0[i + 1] - mag2[i + 1]);
    }
    for (i = 0; i < x->fftSize; i++) {
      x->diffY[i + x->radius] = 0.5 * (mag1[i + 2] - mag1[i]);
    }

    // computing structure tensor
    for (i = 0; i < x->fftSize; i++) {
      xx[i] = 0.0;
      xy[i] = 0.0;
      yy[i] = 0.0;
      for (j = 0; j < x->width; j++) {
        xx[i] += x->diffX[i + j] * x->diffX[i + j] * x->kernel[j];
        xy[i] += x->diffX[i + j] * x->diffY[i + j] * x->kernel[j];
        yy[i] += x->diffY[i + j] * x->diffY[i + j] * x->kernel[j];
      }
    }
    for (i = 0; i < x->fftSize; i++) {
      a00 = 0.0;
      a01 = 0.0;
      a11 = 0.0;
      for (j = 0; j < x->width; j++) {
        k = (x->rowCount + j) % x->width;
        a00 += x->rowXX[k][i] * x->kernel[j];
        a01 += x->rowXY[k][i] * x->kernel[j];
        a11 += x->rowYY[k][i] * x->kernel[j];
      }
      // finding anisotropy and direction (normalized and gamma-corrected
      // according to thresholds)
      if (a00 && a01 && a11) {
        trc = 0.5 * (a00 + a11);
        det = a00 * a11 - a01 * a01;
        d = sqrt(trc * trc - det);
        l = trc - d;
        m = trc + d;
        anisotropy = pow((m - l) / (m + l), 2.0 * x->gammaIso);
        direction =
            pow(fabs(atan((m - a11) / a01)) / (0.5 * SDT_PI), x->gammaDir);
      } else {
        anisotropy = 0.0;
        direction = 0.0;
      }

      // computing component weights
      perc = anisotropy * direction;
      perc *= perc;
      harm = anisotropy * (1.0 - direction);
      harm *= harm;
      rest = 1.0 - anisotropy;
      rest *= rest;
      tot = perc + harm + rest;
      perc /= tot;
      harm /= tot;
      rest /= tot;

      // resynthesis
      x->percFFT[i].r = fftC[i].r * perc;
      x->percFFT[i].i = fftC[i].i * perc;
      x->harmFFT[i].r = fftC[i].r * harm;
      x->harmFFT[i].i = fftC[i].i * harm;
      x->restFFT[i].r = fftC[i].r * rest;
      x->restFFT[i].i = fftC[i].i * rest;
    }

    // inverse FFTs
    SDTFFT_ifftr(x->fftPlan, x->percFFT, x->percFrame);
    SDTFFT_ifftr(x->fftPlan, x->harmFFT, x->harmFrame);
    SDTFFT_ifftr(x->fftPlan, x->restFFT, x->restFrame);

    // overlap/add synthesized frames
    for (i = 1; i <= x->hopSize; i++) {
      j = (x->size + x->bufCount - i) % x->size;
      x->percOut[j] = 0.0;
      x->harmOut[j] = 0.0;
      x->restOut[j] = 0.0;
    }
    for (i = 0; i < x->size; i++) {
      j = (x->bufCount + i) % x->size;
      x->percOut[j] += x->percFrame[i] * x->norm;
      x->harmOut[j] += x->harmFrame[i] * x->norm;
      x->restOut[j] += x->restFrame[i] * x->norm;
    }
  }

  // output
  outs[0] = x->percOut[x->bufCount];
  outs[1] = x->harmOut[x->bufCount];
  outs[2] = x->restOut[x->bufCount];
}

/* Upstream source: src/SDTEffects.c */
#line 1 "src/SDTEffects.c"

/* Upstream source: src/SDTEffects.h */
#line 1 "src/SDTEffects.h"

/* Already included: src/SDTCommonMacros.h */

#line 1 "src/SDTEffects.h"


/* Already included: src/SDTJSON.h */

#line 2 "src/SDTEffects.h"


/** @file SDTEffects.h
@defgroup effects SDTEffects.h: Digital audio effects
Algorithms for audio post-processing, such as reverberation and pitch shifting
@{ */

#ifndef SDT_EFFECTS_H
#define SDT_EFFECTS_H

#ifdef __cplusplus
extern "C" {
#endif

/** @defgroup reverb Reverb
Artificial reverberator based on Feedback Delay Networks, as found in
D. Rocchesso, "Maximally diffusive yet efficient feedback delay networks
for artificial reverberation", Signal Processing Letters, IEEE 4.9 (1997):
252-255.
@{ */

/** @brief Opaque data structure for a reverberator object. */
typedef struct SDTReverb SDTReverb;

#define SDT_REVERB_MAXDELAY_DEFAULT 44100

/** @brief Object constructor.
@param[in] maxDelay Maximum length of the delay lines, in samples
@return Pointer to the new instance */
extern SDTReverb *SDTReverb_new(long maxDelay);

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTReverb_free(SDTReverb *x);

/** @brief Deep-copies a reverberator.
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTReverb *SDTReverb_copy(SDTReverb *dest, const SDTReverb *src,
                                 unsigned char unsafe);

/** @brief Registers a reverberator into the reverberators list with a unique
ID.
@param[in] x Reverb instance to register
@param[in] key Unique ID assigned to the reverberator instance
@return Zero on success, otherwise one */
extern int SDT_registerReverb(SDTReverb *x, const char *key);

/** @brief Queries the reverberators list by its unique ID. If a reverberator
with the ID is present, a pointer to the reverberator is returned. Otherwise, a
NULL pointer is returned.
@param[in] key Unique ID assigned to the reverberator instance
@return Reverb instance pointer */
extern SDTReverb *SDT_getReverb(const char *key);

/** @brief Unregisters a reverberator from the reverberator list. If a
reverberator with the given ID is present, it is unregistered from the list.
@param[in] key Unique ID of the reverberator instance to
unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterReverb(const char *key);

/** @brief Gets the maximum delay.
@return Maximum length of the delay lines, in samples */
extern long SDTReverb_getMaxDelay(const SDTReverb *x);

/** @brief Gets the room width.
@return Room width, in m */
extern double SDTReverb_getXSize(const SDTReverb *x);

/** @brief Gets the room height.
@return Room height, in m */
extern double SDTReverb_getYSize(const SDTReverb *x);

/** @brief Gets the room depth.
@return Room depth, in m */
extern double SDTReverb_getZSize(const SDTReverb *x);

/** @brief Gets how randomly distributed are the resonant modes.
This parameter is directly proportional to the irregularity of the shape of the
room.
@return Randomness in the modal distribution [0, 1] */
extern double SDTReverb_getRandomness(const SDTReverb *x);

/** @brief Gets the global, frequency-independent reverberation time.
@return Reverberation time, in s */
extern double SDTReverb_getTime(const SDTReverb *x);

/** @brief Gets the reverberation time at 1kHz.
@return Reverberation time at 1kHz, in s */
extern double SDTReverb_getTime1k(const SDTReverb *x);

/** @brief Represent a reverberator as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTReverb_toJSON(const SDTReverb *x);

/** @brief Initialize a reverberator from a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern SDTReverb *SDTReverb_fromJSON(const json_value *x);

/** @brief Set parameters of a reverberator from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTReverb *SDTReverb_setParams(SDTReverb *x, const json_value *j,
                                      unsigned char unsafe);

/** @brief Sets the maximum delay.
@param[in] f Maximum length of the delay lines, in samples */
extern void SDTReverb_setMaxDelay(SDTReverb *x, long f);

/** @brief Sets the room width.

You should call #SDTReverb_update after this function.
@param[in] f Room width, in m */
extern void SDTReverb_setXSize(SDTReverb *x, double f);

/** @brief Sets the room height.

You should call #SDTReverb_update after this function.
@param[in] f Room height, in m */
extern void SDTReverb_setYSize(SDTReverb *x, double f);

/** @brief Sets the room depth.

You should call #SDTReverb_update after this function.
@param[in] f Room depth, in m */
extern void SDTReverb_setZSize(SDTReverb *x, double f);

/** @brief Sets how randomly distributed are the resonant modes.
This parameter is directly proportional to the irregularity of the shape of the
room.

You should call #SDTReverb_update after this function.
@param[in] f Randomness in the modal distribution [0, 1] */
extern void SDTReverb_setRandomness(SDTReverb *x, double f);

/** @brief Sets the global, frequency-independent reverberation time.

You should call #SDTReverb_update after this function.
@param[in] f Reverberation time, in s */
extern void SDTReverb_setTime(SDTReverb *x, double f);

/** @brief Sets the reverberation time at 1kHz.

You should call #SDTReverb_update after this function.
@param[in] f Reverberation time at 1kHz, in s */
extern void SDTReverb_setTime1k(SDTReverb *x, double f);

/** @brief Updates the internal filters.
Call this function after changing the sample rate or any parameter. */
extern void SDTReverb_update(SDTReverb *x);

/** @brief Signal processing routine.
Call this function at sample rate to compute the reverberated signal.
@param[in] in Input sample
@return Output sample */
extern double SDTReverb_dsp(SDTReverb *x, double in);

/** @} */

/** @defgroup pitchshift Pitch shift
Frequency domain pitch shifter, useful to simulate doppler effect
or other applications requiring pitch shifting.
@{ */

/** @brief Opaque data structure for a pitch shifter object. */
typedef struct SDTPitchShift SDTPitchShift;

#define SDT_PITCHSHIFT_SIZE_DEFAULT 2048
#define SDT_PITCHSHIFT_OVERSAMPLE_DEFAULT 4

/** @brief Object constructor.
@param[in] size Internal buffer size, in samples
@param[in] oversample FFT oversampling rate
@return Pointer to the new instance */
extern SDTPitchShift *SDTPitchShift_new(int size, int oversample);

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTPitchShift_free(SDTPitchShift *x);

/** @brief Deep-copies a pitch shifter.
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTPitchShift *SDTPitchShift_copy(SDTPitchShift *dest,
                                         const SDTPitchShift *src,
                                         unsigned char unsafe);

/** @brief Registers a pitch shifter into the pitch shifters list with a unique
ID.
@param[in] x PitchShift instance to register
@param[in] key Unique ID assigned to the pitch shifter instance
@return Zero on success, otherwise one */
extern int SDT_registerPitchShift(SDTPitchShift *x, const char *key);

/** @brief Queries the pitch shifters list by its unique ID. If a pitch shifter
with the ID is present, a pointer to the pitch shifter is returned. Otherwise, a
NULL pointer is returned.
@param[in] key Unique ID assigned to the pitch shifter instance
@return PitchShift instance pointer */
extern SDTPitchShift *SDT_getPitchShift(const char *key);

/** @brief Unregisters a pitch shifter from the pitch shifters list. If a pitch
shifter with the given ID is present, it is unregistered from the list.
@param[in] key Unique ID of the pitch shifter instance to unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterPitchShift(const char *key);

/** @brief Gets the internal buffer size.
@return Internal buffer size, in samples */
extern int SDTPitchShift_getSize(const SDTPitchShift *x);

/** @brief Gets the FFT oversampling rate.
@return FFT oversampling rate */
extern int SDTPitchShift_getOversample(const SDTPitchShift *x);

/** @brief Gets the pitch shifting ratio.
@return New pitch / original pitch ratio */
extern double SDTPitchShift_getRatio(const SDTPitchShift *x);

/** @brief Gets the analysis window overlapping ratio.
@return Overlap ratio [0.0, 1.0] */
extern double SDTPitchShift_getOverlap(const SDTPitchShift *x);

/** @brief Represent a pitch shifter as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTPitchShift_toJSON(const SDTPitchShift *x);

/** @brief Initialize a pitch shifter from a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern SDTPitchShift *SDTPitchShift_fromJSON(const json_value *x);

/** @brief Set parameters of a pitch shifter from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTPitchShift *SDTPitchShift_setParams(SDTPitchShift *x,
                                              const json_value *j,
                                              unsigned char unsafe);

/** @brief Sets the internal buffer size.
@param[in] f Internal buffer size, in samples */
extern void SDTPitchShift_setSize(SDTPitchShift *x, int f);

/** @brief Sets the FFT oversampling rate.
@param[in] f FFT oversampling rate */
extern void SDTPitchShift_setOversample(SDTPitchShift *x, int f);

/** @brief Sets the pitch shifting ratio.
@param[in] f New pitch / original pitch ratio */
extern void SDTPitchShift_setRatio(SDTPitchShift *x, double f);

/** @brief Sets the analysis window overlapping ratio.
Accepted values go from 0.0 to 1.0, with 0.0 meaning no overlap
and 1.0 meaning total overlap.
@param[in] x Pointer to the instance
@param[in] f Overlap ratio [0.0, 1.0] */
extern void SDTPitchShift_setOverlap(SDTPitchShift *x, double f);

/** @brief Signal processing routine.
Call this function at sample rate to compute the pitch shifted signal.
@param[in] in Input sample
@return Output sample */
extern double SDTPitchShift_dsp(SDTPitchShift *x, double in);

/** @} */

#ifdef __cplusplus
};
#endif

#endif

/** @} */

#line 1 "src/SDTEffects.c"


#include <math.h>
#include <stdlib.h>
#include <string.h>

/* Already included: src/SDTCommon.h */

#line 7 "src/SDTEffects.c"


/* Already included: src/SDTComplex.h */

#line 8 "src/SDTEffects.c"


/* Already included: src/SDTFFT.h */

#line 9 "src/SDTEffects.c"


/* Already included: src/SDTFilters.h */

#line 10 "src/SDTEffects.c"


/* Already included: src/SDTStructs.h */

#line 11 "src/SDTEffects.c"


#define _SDT_REVERB_NMODES 15

static const double modes[_SDT_REVERB_NMODES][3] = {
    {1, 0, 0}, {0, 2, 1}, {1, 0, 1}, {2, 1, 0}, {0, 1, 1},
    {1, 1, 1}, {1, 1, 0}, {0, 1, 2}, {1, 2, 1}, {1, 2, 0},
    {0, 0, 1}, {2, 1, 1}, {0, 1, 0}, {1, 0, 2}, {2, 0, 1}};

struct SDTReverb {
  SDTDelay *delays[_SDT_REVERB_NMODES];
  SDTOnePole *filters[_SDT_REVERB_NMODES];
  double g[_SDT_REVERB_NMODES], v[2 * _SDT_REVERB_NMODES],
      r[_SDT_REVERB_NMODES], xSize, ySize, zSize, randomness, time, time1k;
};

SDTReverb *SDTReverb_new(long maxDelay) {
  SDTReverb *x;
  int i;

  x = (SDTReverb *)malloc(sizeof(SDTReverb));
  for (i = 0; i < _SDT_REVERB_NMODES; i++) {
    x->delays[i] = SDTDelay_new(maxDelay);
    x->filters[i] = SDTOnePole_new();
    x->g[i] = 0.0;
    x->v[i] = 0.0;
    x->v[i + _SDT_REVERB_NMODES] = 0.0;
    x->r[i] = 2.0 * SDT_frand() - 1.0;
  }
  x->xSize = 4.0;
  x->ySize = 5.0;
  x->zSize = 3.0;
  x->randomness = 0.0;
  x->time = 4.0;
  x->time1k = 3.6;
  return x;
}

void SDTReverb_free(SDTReverb *x) {
  int i;

  for (i = 0; i < _SDT_REVERB_NMODES; i++) {
    SDTDelay_free(x->delays[i]);
    SDTOnePole_free(x->filters[i]);
  }
  free(x);
}

void SDTReverb_setMaxDelay(SDTReverb *x, long f) {
  for (unsigned int i = 0; i < _SDT_REVERB_NMODES; i++) {
    SDTDelay_free(x->delays[i]);
    x->delays[i] = SDTDelay_new(f);
  }
  SDTReverb_update(x);
}

_SDT_COPY_FUNCTION(Reverb)

_SDT_HASHMAP_FUNCTIONS(Reverb)

json_value *SDTReverb_toJSON(const SDTReverb *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "maxDelay", json_integer_new(SDTReverb_getMaxDelay(x)));
  json_object_push(obj, "xSize", json_double_new(SDTReverb_getXSize(x)));
  json_object_push(obj, "ySize", json_double_new(SDTReverb_getYSize(x)));
  json_object_push(obj, "zSize", json_double_new(SDTReverb_getZSize(x)));
  json_object_push(obj, "randomness",
                   json_double_new(SDTReverb_getRandomness(x)));
  json_object_push(obj, "time", json_double_new(SDTReverb_getTime(x)));
  json_object_push(obj, "time1k", json_double_new(SDTReverb_getTime1k(x)));
  return obj;
}

SDTReverb *SDTReverb_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;

  long maxDelay = SDT_REVERB_MAXDELAY_DEFAULT;
  _SDT_GET_PARAM_FROM_JSON(maxDelay, x, maxDelay, integer);

  SDTReverb *y = SDTReverb_new(maxDelay);
  return SDTReverb_setParams(y, x, 0);
}

SDTReverb *SDTReverb_setParams(SDTReverb *x, const json_value *j,
                               unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_UNSAFE_PARAM_FROM_JSON(Reverb, x, j, MaxDelay, maxDelay, integer,
                                  unsafe);

  _SDT_SET_DOUBLE_FROM_JSON(Reverb, x, j, XSize, xSize);
  _SDT_SET_DOUBLE_FROM_JSON(Reverb, x, j, YSize, ySize);
  _SDT_SET_DOUBLE_FROM_JSON(Reverb, x, j, ZSize, zSize);
  _SDT_SET_DOUBLE_FROM_JSON(Reverb, x, j, Randomness, randomness);
  _SDT_SET_DOUBLE_FROM_JSON(Reverb, x, j, Time, time);
  _SDT_SET_DOUBLE_FROM_JSON(Reverb, x, j, Time1k, time1k);

  return x;
}

long SDTReverb_getMaxDelay(const SDTReverb *x) {
  return SDTDelay_getMaxDelay(x->delays[0]);
}

double SDTReverb_getXSize(const SDTReverb *x) { return x->xSize; }

double SDTReverb_getYSize(const SDTReverb *x) { return x->ySize; }

double SDTReverb_getZSize(const SDTReverb *x) { return x->zSize; }

double SDTReverb_getRandomness(const SDTReverb *x) { return x->randomness; }

double SDTReverb_getTime(const SDTReverb *x) { return x->time; }

double SDTReverb_getTime1k(const SDTReverb *x) { return x->time1k; }

void SDTReverb_update(SDTReverb *x) {
  double xMode, yMode, zMode, freq, delay, gi, gw, a, b, c, d;
  int i;

  for (i = 0; i < _SDT_REVERB_NMODES; i++) {
    xMode = modes[i][0] / x->xSize;
    yMode = modes[i][1] / x->ySize;
    zMode = modes[i][2] / x->zSize;
    freq =
        0.5 * SDT_MACH1 * sqrt(xMode * xMode + yMode * yMode + zMode * zMode);
    delay = SDT_sampleRate * (1.0 + x->randomness * x->r[i]) / freq;
    SDTDelay_setDelay(x->delays[i], delay);
    gi = fmax(0.0, pow(10.0, -3.0 * delay * SDT_timeStep / x->time));
    x->g[i] = gi;
    gw = fmax(
        0.0,
        pow(10.0, -3.0 * delay * SDT_timeStep / fmin(x->time1k, x->time)) / gi);
    a = gw * gw - 1.0;
    b = (gw * gw * cos(SDT_TWOPI * 1000 * SDT_timeStep) - 1.0);
    c = a;
    d = fmin(0.0, (-b - sqrt(b * b - a * c)) / a);
    SDTOnePole_setFeedback(x->filters[i], d);
  }
}

void SDTReverb_setXSize(SDTReverb *x, double f) { x->xSize = fmax(0.0, f); }

void SDTReverb_setYSize(SDTReverb *x, double f) { x->ySize = fmax(0.0, f); }

void SDTReverb_setZSize(SDTReverb *x, double f) { x->zSize = fmax(0.0, f); }

void SDTReverb_setRandomness(SDTReverb *x, double f) {
  x->randomness = SDT_fclip(f, 0.0, 1.0);
}

void SDTReverb_setTime(SDTReverb *x, double f) { x->time = fmax(0.0, f); }

void SDTReverb_setTime1k(SDTReverb *x, double f) { x->time1k = fmax(0.0, f); }

double SDTReverb_dsp(SDTReverb *x, double in) {
  double a, b, c, d, *s, out;
  int i;

  out = 0.0;

  for (i = 0; i < _SDT_REVERB_NMODES; i++) {
    s = &x->v[i];
    b = s[1] + s[2] + s[3] + s[5] + s[6] + s[9] + s[11];
    c = s[0] + s[4] + s[7] + s[8] + s[10] + s[12] + s[13] + s[14];
    a = 0.25 * (b - c);
    d = SDTDelay_dsp(x->delays[i], in + a);
    x->v[i] = x->g[i] * SDTOnePole_dsp(x->filters[i], d);
    out += x->v[i];
  }
  memcpy(&x->v[_SDT_REVERB_NMODES], x->v, 14 * sizeof(double));
  return out / ((double)_SDT_REVERB_NMODES);
}

//-------------------------------------------------------------------------------------//

struct SDTPitchShift {
  double *buf, *win, *dWin, *pow, *fqs, *aFrame, *dFrame, *sFrame, *phs, *out,
      ratio, gain;
  SDTComplex *aFFT, *dFFT, *sFFT;
  SDTFFT *fftPlan;
  int i, j, size, winSize, fftSize, hopSize;
};

SDTPitchShift *SDTPitchShift_new(int size, int oversample) {
  SDTPitchShift *x;
  int i, winSize, fftSize;

  winSize = size * oversample;
  fftSize = winSize / 2 + 1;
  x = (SDTPitchShift *)malloc(sizeof(SDTPitchShift));
  x->buf = (double *)malloc(size * sizeof(double));
  x->win = (double *)malloc(size * sizeof(double));
  x->dWin = (double *)malloc(size * sizeof(double));
  x->pow = (double *)malloc(fftSize * sizeof(double));
  x->fqs = (double *)malloc(fftSize * sizeof(double));
  x->aFrame = (double *)malloc(winSize * sizeof(double));
  x->dFrame = (double *)malloc(winSize * sizeof(double));
  x->sFrame = (double *)malloc(winSize * sizeof(double));
  x->phs = (double *)malloc(fftSize * sizeof(double));
  x->out = (double *)malloc(size * sizeof(double));
  x->aFFT = (SDTComplex *)malloc(fftSize * sizeof(SDTComplex));
  x->dFFT = (SDTComplex *)malloc(fftSize * sizeof(SDTComplex));
  x->sFFT = (SDTComplex *)malloc(fftSize * sizeof(SDTComplex));
  for (i = 0; i < size; i++) {
    x->buf[i] = 0.0;
    x->win[i] = 0.5 - 0.5 * cos(SDT_TWOPI * i / size);
    x->dWin[i] = SDT_PI / size * sin(SDT_TWOPI * i / size);
    x->out[i] = 0.0;
  }
  for (i = 0; i < winSize; i++) {
    x->aFrame[i] = 0.0;
    x->dFrame[i] = 0.0;
    x->sFrame[i] = 0.0;
  }
  for (i = 0; i < fftSize; i++) {
    x->pow[i] = 0.0;
    x->fqs[i] = SDT_TWOPI * i / winSize;
    x->phs[i] = 0.0;
    x->aFFT[i].r = 0.0;
    x->aFFT[i].i = 0.0;
    x->dFFT[i].r = 0.0;
    x->dFFT[i].i = 0.0;
    x->sFFT[i].r = 0.0;
    x->sFFT[i].i = 0.0;
  }
  x->ratio = 1.0;
  x->gain = 0.0;
  x->fftPlan = SDTFFT_new(fftSize - 1);
  x->i = 0;
  x->j = 0;
  x->size = size;
  x->winSize = winSize;
  x->fftSize = fftSize;
  x->hopSize = size / 4;
  return x;
}

void SDTPitchShift_free(SDTPitchShift *x) {
  free(x->buf);
  free(x->win);
  free(x->dWin);
  free(x->out);
  free(x->aFrame);
  free(x->dFrame);
  free(x->sFrame);
  free(x->pow);
  free(x->fqs);
  free(x->aFFT);
  free(x->dFFT);
  free(x->sFFT);
  free(x->phs);
  SDTFFT_free(x->fftPlan);
  free(x);
}

void SDTPitchShift_setSize(SDTPitchShift *x, int f) {
  if (f <= 0) return;
  free(x->buf);
  free(x->win);
  free(x->dWin);
  free(x->out);
  free(x->aFrame);
  free(x->dFrame);
  free(x->sFrame);
  free(x->pow);
  free(x->fqs);
  free(x->aFFT);
  free(x->dFFT);
  free(x->sFFT);
  free(x->phs);
  SDTFFT_free(x->fftPlan);

  int winSize = f * x->winSize / x->size;
  int fftSize = winSize / 2 + 1;

  x->buf = (double *)calloc(f, sizeof(double));
  x->win = (double *)malloc(f * sizeof(double));
  x->dWin = (double *)malloc(f * sizeof(double));
  x->pow = (double *)calloc(fftSize, sizeof(double));
  x->fqs = (double *)malloc(fftSize * sizeof(double));
  x->aFrame = (double *)calloc(winSize, sizeof(double));
  x->dFrame = (double *)calloc(winSize, sizeof(double));
  x->sFrame = (double *)calloc(winSize, sizeof(double));
  x->phs = (double *)calloc(fftSize, sizeof(double));
  x->out = (double *)calloc(f, sizeof(double));
  x->aFFT = (SDTComplex *)calloc(fftSize, sizeof(SDTComplex));
  x->dFFT = (SDTComplex *)calloc(fftSize, sizeof(SDTComplex));
  x->sFFT = (SDTComplex *)calloc(fftSize, sizeof(SDTComplex));
  x->fftPlan = SDTFFT_new(fftSize - 1);
  for (unsigned int i = 0; i < f; i++) {
    x->win[i] = 0.5 - 0.5 * cos(SDT_TWOPI * i / f);
    x->dWin[i] = SDT_PI / f * sin(SDT_TWOPI * i / f);
  }
  for (unsigned int i = 0; i < fftSize; i++)
    x->fqs[i] = SDT_TWOPI * i / winSize;

  x->i = 0;
  x->j = 0;
  x->hopSize = f * x->hopSize / x->size;
  x->winSize = winSize;
  x->fftSize = fftSize;
  x->size = f;
}

void SDTPitchShift_setOversample(SDTPitchShift *x, int f) {
  if (f < 1) return;
  free(x->aFrame);
  free(x->dFrame);
  free(x->sFrame);
  free(x->pow);
  free(x->fqs);
  free(x->aFFT);
  free(x->dFFT);
  free(x->sFFT);
  free(x->phs);
  SDTFFT_free(x->fftPlan);

  int winSize = f * x->size;
  int fftSize = winSize / 2 + 1;

  x->pow = (double *)calloc(fftSize, sizeof(double));
  x->fqs = (double *)malloc(fftSize * sizeof(double));
  x->aFrame = (double *)calloc(winSize, sizeof(double));
  x->dFrame = (double *)calloc(winSize, sizeof(double));
  x->sFrame = (double *)calloc(winSize, sizeof(double));
  x->phs = (double *)calloc(fftSize, sizeof(double));
  x->aFFT = (SDTComplex *)calloc(fftSize, sizeof(SDTComplex));
  x->dFFT = (SDTComplex *)calloc(fftSize, sizeof(SDTComplex));
  x->sFFT = (SDTComplex *)calloc(fftSize, sizeof(SDTComplex));
  x->fftPlan = SDTFFT_new(fftSize - 1);
  for (unsigned int i = 0; i < fftSize; i++)
    x->fqs[i] = SDT_TWOPI * i / winSize;

  x->i = 0;
  x->j = 0;
  x->winSize = winSize;
  x->fftSize = fftSize;
}

_SDT_COPY_FUNCTION(PitchShift)

_SDT_HASHMAP_FUNCTIONS(PitchShift)

SDTPitchShift *SDTPitchShift_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;

  unsigned int size = SDT_PITCHSHIFT_SIZE_DEFAULT;
  _SDT_GET_PARAM_FROM_JSON(size, x, size, integer);

  unsigned int oversample = SDT_PITCHSHIFT_OVERSAMPLE_DEFAULT;
  _SDT_GET_PARAM_FROM_JSON(oversample, x, oversample, integer);

  SDTPitchShift *y = SDTPitchShift_new(size, oversample);
  return SDTPitchShift_setParams(y, x, 0);
}

SDTPitchShift *SDTPitchShift_setParams(SDTPitchShift *x, const json_value *j,
                                       unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_UNSAFE_PARAM_FROM_JSON(PitchShift, x, j, Size, size, integer,
                                  unsafe);
  _SDT_SET_UNSAFE_PARAM_FROM_JSON(PitchShift, x, j, Oversample, oversample,
                                  integer, unsafe);

  _SDT_SET_DOUBLE_FROM_JSON(PitchShift, x, j, Ratio, ratio);
  _SDT_SET_DOUBLE_FROM_JSON(PitchShift, x, j, Overlap, overlap);

  return x;
}

json_value *SDTPitchShift_toJSON(const SDTPitchShift *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "size", json_integer_new(SDTPitchShift_getSize(x)));
  json_object_push(obj, "oversample",
                   json_integer_new(SDTPitchShift_getOversample(x)));
  json_object_push(obj, "ratio", json_double_new(SDTPitchShift_getRatio(x)));
  json_object_push(obj, "overlap",
                   json_double_new(SDTPitchShift_getOverlap(x)));
  return obj;
}

int SDTPitchShift_getSize(const SDTPitchShift *x) { return x->size; }

int SDTPitchShift_getOversample(const SDTPitchShift *x) {
  return x->winSize / x->size;
}

double SDTPitchShift_getRatio(const SDTPitchShift *x) { return x->ratio; }

double SDTPitchShift_getOverlap(const SDTPitchShift *x) {
  return 1 - ((double)x->hopSize) / x->size;
}

void SDTPitchShift_setRatio(SDTPitchShift *x, double f) {
  x->ratio = fmax(f, 0.0);
}

void SDTPitchShift_setOverlap(SDTPitchShift *x, double f) {
  x->hopSize = SDT_fclip(x->size * (1.0 - f), 1.0, x->size);
  x->gain = 4.0 * x->hopSize / (SDT_SQRT2 * x->size);
}

double SDTPitchShift_dsp(SDTPitchShift *x, double in) {
  double power, diff, freq, dFreq, shift;
  SDTComplex w;
  int i, j, k;

  x->buf[x->i] = in;
  x->i = (x->i + 1) % x->size;
  x->j = (x->j + 1) % x->hopSize;
  if (!x->j) {
    for (i = 0; i < x->size; i++) {
      j = (x->i + i) % x->size;
      k = (x->winSize - x->size / 2 + i) % x->winSize;
      x->aFrame[k] = x->buf[j] * x->win[i];
      x->dFrame[k] = x->buf[j] * x->dWin[i];
    }
    SDTFFT_fftr(x->fftPlan, x->aFrame, x->aFFT);
    SDTFFT_fftr(x->fftPlan, x->dFrame, x->dFFT);
    for (i = 0; i < x->fftSize; i++) {
      x->sFFT[i].r = 0.0;
      x->sFFT[i].i = 0.0;
    }
    for (i = 0; i < x->fftSize; i++) {
      power = x->aFFT[i].r * x->aFFT[i].r + x->aFFT[i].i * x->aFFT[i].i;
      if (power > 4.0 * x->pow[i]) x->phs[i] = 0.0;
      x->pow[i] = power;
      diff = power > 0.0
                 ? (x->dFFT[i].i * x->aFFT[i].r - x->dFFT[i].r * x->aFFT[i].i) /
                       power
                 : 0.0;
      freq = x->fqs[i] - diff;
      dFreq = freq * (x->ratio - 1.0);
      shift = dFreq * x->winSize / SDT_TWOPI;
      x->phs[i] = fmod(x->phs[i] + dFreq * x->hopSize, SDT_TWOPI);
      k = round(i + shift);
      if (k >= 0 && k < x->fftSize) {
        w.r = cos(x->phs[i]);
        w.i = sin(x->phs[i]);
        x->sFFT[k].r += x->aFFT[i].r * w.r - x->aFFT[i].i * w.i;
        x->sFFT[k].i += x->aFFT[i].r * w.i + x->aFFT[i].i * w.r;
      }
    }
    SDTFFT_ifftr(x->fftPlan, x->sFFT, x->sFrame);
    for (i = 1; i <= x->hopSize; i++) {
      j = (x->size + x->i - i) % x->size;
      x->out[j] = 0.0;
    }
    for (i = 0; i < x->size; i++) {
      j = (x->i + i) % x->size;
      k = (x->winSize - x->size / 2 + i) % x->winSize;
      x->out[j] += x->gain * x->sFrame[k] * x->win[i] / x->winSize;
    }
  }
  return x->out[x->i];
}

/* Upstream source: src/SDTFFT.c */
#line 1 "src/SDTFFT.c"

/* Already included: src/SDTFFT.h */

#line 1 "src/SDTFFT.c"

#include <math.h>
#include <stdlib.h>

/* Already included: src/SDTCommon.h */

#line 4 "src/SDTFFT.c"


struct SDTFFT {
  SDTComplex *fftPhasors, *ifftPhasors, *fftrPhasors, *ifftrPhasors;
  unsigned int *twiddles, n;
};

SDTFFT *SDTFFT_new(unsigned int n) {
  SDTFFT *x;
  double log2n, cw, rw;
  unsigned int bits, i;

  log2n = log2(n);
  bits = (unsigned int)log2n;
  if (bits != log2n) return NULL;
  x = (SDTFFT *)malloc(sizeof(SDTFFT));
  x->fftPhasors = (SDTComplex *)malloc(n * sizeof(SDTComplex));
  x->ifftPhasors = (SDTComplex *)malloc(n * sizeof(SDTComplex));
  x->fftrPhasors = (SDTComplex *)malloc(n * sizeof(SDTComplex));
  x->ifftrPhasors = (SDTComplex *)malloc(n * sizeof(SDTComplex));
  x->twiddles = (unsigned int *)malloc(n * sizeof(unsigned int));
  for (i = 0; i < n; i++) {
    cw = SDT_TWOPI * i / n;
    rw = SDT_PI * ((double)i / n + 0.5);
    x->fftPhasors[i].r = cos(-cw);
    x->fftPhasors[i].i = sin(-cw);
    x->ifftPhasors[i].r = cos(cw);
    x->ifftPhasors[i].i = sin(cw);
    x->fftrPhasors[i].r = cos(-rw);
    x->fftrPhasors[i].i = sin(-rw);
    x->ifftrPhasors[i].r = cos(rw);
    x->ifftrPhasors[i].i = sin(rw);
    x->twiddles[i] = SDT_bitReverse(i, bits);
  }
  x->n = n;
  return x;
}

void SDTFFT_free(SDTFFT *x) {
  free(x->fftPhasors);
  free(x->ifftPhasors);
  free(x->fftrPhasors);
  free(x->ifftrPhasors);
  free(x->twiddles);
  free(x);
}

void SDTFFT_fft(SDTFFT *x, int inverse, SDTComplex *in, SDTComplex *out) {
  SDTComplex *phasors, factor;
  unsigned int i, size, halfSize, offset, j, p, q;

  if (!inverse)
    phasors = x->fftPhasors;
  else
    phasors = x->ifftPhasors;
  for (i = 0; i < x->n; i++) {
    out[i] = in[x->twiddles[i]];
  }
  for (size = 2; size <= x->n; size <<= 1) {
    halfSize = size >> 1;
    for (offset = 0; offset < x->n; offset += size) {
      for (i = 0; i < halfSize; i++) {
        j = i * (x->n / size);
        p = offset + i;
        q = p + halfSize;
        factor.r = phasors[j].r * out[q].r - phasors[j].i * out[q].i;
        factor.i = phasors[j].r * out[q].i + phasors[j].i * out[q].r;
        out[q].r = out[p].r - factor.r;
        out[q].i = out[p].i - factor.i;
        out[p].r = out[p].r + factor.r;
        out[p].i = out[p].i + factor.i;
      }
    }
  }
}

void SDTFFT_fftr(SDTFFT *x, double *in, SDTComplex *out) {
  SDTComplex tmp[x->n], sum, dif, mul;
  unsigned int i, j;

  SDTFFT_fft(x, 0, (SDTComplex *)in, tmp);
  out[0].r = tmp[0].r + tmp[0].i;
  out[0].i = 0.0;
  out[x->n].r = tmp[0].r - tmp[0].i;
  out[x->n].i = 0.0;
  for (i = 1; i <= x->n / 2; i++) {
    j = x->n - i;
    sum.r = tmp[i].r + tmp[j].r;
    sum.i = tmp[i].i - tmp[j].i;
    dif.r = tmp[i].r - tmp[j].r;
    dif.i = tmp[i].i + tmp[j].i;
    mul.r = dif.r * x->fftrPhasors[i].r - dif.i * x->fftrPhasors[i].i;
    mul.i = dif.r * x->fftrPhasors[i].i + dif.i * x->fftrPhasors[i].r;
    out[i].r = 0.5 * (sum.r + mul.r);
    out[i].i = 0.5 * (sum.i + mul.i);
    out[j].r = 0.5 * (sum.r - mul.r);
    out[j].i = 0.5 * (mul.i - sum.i);
  }
}

void SDTFFT_ifftr(SDTFFT *x, SDTComplex *in, double *out) {
  SDTComplex tmp[x->n], sum, dif, mul;
  unsigned int i, j;

  tmp[0].r = in[0].r + in[x->n].r;
  tmp[0].i = in[0].r - in[x->n].r;
  for (i = 1; i <= x->n / 2; i++) {
    j = x->n - i;
    sum.r = in[i].r + in[j].r;
    sum.i = in[i].i - in[j].i;
    dif.r = in[i].r - in[j].r;
    dif.i = in[i].i + in[j].i;
    mul.r = dif.r * x->ifftrPhasors[i].r - dif.i * x->ifftrPhasors[i].i;
    mul.i = dif.r * x->ifftrPhasors[i].i + dif.i * x->ifftrPhasors[i].r;
    tmp[i].r = sum.r + mul.r;
    tmp[i].i = sum.i + mul.i;
    tmp[j].r = sum.r - mul.r;
    tmp[j].i = mul.i - sum.i;
  }
  SDTFFT_fft(x, 1, tmp, (SDTComplex *)out);
}

/* Upstream source: src/SDTFilters.c */
#line 1 "src/SDTFilters.c"

/* Already included: src/SDTFilters.h */

#line 1 "src/SDTFilters.c"


#include <math.h>
#include <stdlib.h>

/* Already included: src/SDTCommon.h */

#line 6 "src/SDTFilters.c"


/* Already included: src/SDTStructs.h */

#line 7 "src/SDTFilters.c"


struct SDTOnePole {
  double b0, a1, y1;
};

SDTOnePole *SDTOnePole_new() {
  SDTOnePole *x;

  x = (SDTOnePole *)malloc(sizeof(SDTOnePole));
  x->b0 = 1.0;
  x->a1 = 0.0;
  x->y1 = 0.0;
  return x;
}

void SDTOnePole_free(SDTOnePole *x) { free(x); }

void SDTOnePole_setFeedback(SDTOnePole *x, double f) {
  x->a1 = SDT_fclip(f, -1.0, 1.0);
  x->b0 = 1.0 - fabs(x->a1);
}

void SDTOnePole_lowpass(SDTOnePole *x, double f) {
  double w;

  w = SDT_fclip(f * SDT_timeStep, 0.0, 0.5);
  x->a1 = -exp(-SDT_TWOPI * w);
  x->b0 = 1.0 + x->a1;
}

void SDTOnePole_highpass(SDTOnePole *x, double f) {
  double w;

  w = SDT_fclip(f * SDT_timeStep, 0.0, 0.5);
  x->a1 = exp(-SDT_TWOPI * (0.5 - w));
  x->b0 = 1.0 - x->a1;
}

double SDTOnePole_dsp(SDTOnePole *x, double in) {
  x->y1 = x->b0 * in - x->a1 * x->y1;
  return x->y1;
}

//-------------------------------------------------------------------------------------//

struct SDTDCFilter {
  double a_, g, y;
};

SDTDCFilter *SDTDCFilter_new() {
  SDTDCFilter *x;

  x = (SDTDCFilter *)malloc(sizeof(SDTDCFilter));
  x->y = 0.0;
  SDTDCFilter_setFeedback(x, 0.0);
  return x;
}

void SDTDCFilter_free(SDTDCFilter *x) { free(x); }

void SDTDCFilter_setFeedback(SDTDCFilter *x, double f) {
  // x->a_ is 1 - feedback
  x->a_ = SDT_fclip(1.0 - f, SDT_MICRO, 1.0);
  // H(z)  = (1 - z^-1) / (1 - feedback * z^-1)
  // H(1)  = 0 => DC cut
  // H(-1) = 2 / (1 + feedback) =>
  // => x->g = (1 + feedback) / 2 makeup gain
  x->g = 1.0 - x->a_ / 2.0;
}

void SDTDCFilter_setFrequency(SDTDCFilter *x, double f) {
  double w = f * SDT_TWOPI * SDT_timeStep;
  double cos_w = cos(w);
  SDTDCFilter_setFeedback(x,
                          (cos_w < SDT_MICRO)  // Avoid division by zero
                              ? 1  // Effectively, set to max feedback allowed
                              : (1 - fabs(sin(w))) / cos_w);
}

double SDTDCFilter_getFeedback(const SDTDCFilter *x) { return 1.0 - x->a_; }

double SDTDCFilter_getFrequency(const SDTDCFilter *x) {
  double a = SDTDCFilter_getFeedback(x);
  return acos(2 * a / (a * a + 1));
}

double SDTDCFilter_dsp(SDTDCFilter *x, double in) {
  double out = x->g * in - x->y;
  x->y = x->a_ * out + x->y;
  return out;
}

//-------------------------------------------------------------------------------------//

struct SDTAllPass {
  double a, x1, y1;
};

SDTAllPass *SDTAllPass_new() {
  SDTAllPass *x;

  x = (SDTAllPass *)malloc(sizeof(SDTAllPass));
  x->a = 0.0;
  x->x1 = 0.0;
  x->y1 = 0.0;
  return x;
}

void SDTAllPass_free(SDTAllPass *x) { free(x); }

void SDTAllPass_setFeedback(SDTAllPass *x, double f) {
  x->a = SDT_fclip(f, -1.0, 1.0);
}

double SDTAllPass_dsp(SDTAllPass *x, double in) {
  x->y1 = x->a * in + x->x1 - x->a * x->y1;
  x->x1 = in;
  return x->y1;
}

//-------------------------------------------------------------------------------------//

struct SDTEnvelope {
  double ta, tr, b0a, a1a, b0r, a1r, y1;
};

static void SDTEnvelope_updateAttack(SDTEnvelope *x) {
  double w = -SDT_TWOPI * SDT_fclip(SDT_timeStep / x->ta, 0.0, 0.5);
  x->a1a = -exp(w);
  x->b0a = 1.0 + x->a1a;
}

static void SDTEnvelope_updateRelease(SDTEnvelope *x) {
  double w = -SDT_TWOPI * SDT_fclip(SDT_timeStep / x->tr, 0.0, 0.5);
  x->a1r = -exp(w);
  x->b0r = 1.0 + x->a1r;
}

void SDTEnvelope_update(SDTEnvelope *x) {
  SDTEnvelope_updateAttack(x);
  SDTEnvelope_updateRelease(x);
}

SDTEnvelope *SDTEnvelope_new() {
  SDTEnvelope *x;

  x = (SDTEnvelope *)malloc(sizeof(SDTEnvelope));
  x->b0a = 1.0;
  x->a1a = 0.0;
  x->b0r = 1.0;
  x->a1r = 0.0;
  x->y1 = 0.0;
  return x;
}

void SDTEnvelope_free(SDTEnvelope *x) { free(x); }

_SDT_COPY_FUNCTION(Envelope)

_SDT_HASHMAP_FUNCTIONS(Envelope)

json_value *SDTEnvelope_toJSON(const SDTEnvelope *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "attack", json_double_new(SDTEnvelope_getAttack(x)));
  json_object_push(obj, "release", json_double_new(SDTEnvelope_getRelease(x)));
  return obj;
}

SDTEnvelope *SDTEnvelope_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;

  SDTEnvelope *y = SDTEnvelope_new();
  return SDTEnvelope_setParams(y, x, 0);
}

SDTEnvelope *SDTEnvelope_setParams(SDTEnvelope *x, const json_value *j,
                                   unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_DOUBLE_FROM_JSON(Envelope, x, j, Attack, attack);
  _SDT_SET_DOUBLE_FROM_JSON(Envelope, x, j, Release, release);

  return x;
}

double SDTEnvelope_getAttack(const SDTEnvelope *x) { return x->ta; }

double SDTEnvelope_getRelease(const SDTEnvelope *x) { return x->tr; }

void SDTEnvelope_setAttack(SDTEnvelope *x, double a) {
  x->ta = a;
  SDTEnvelope_updateAttack(x);
}

void SDTEnvelope_setRelease(SDTEnvelope *x, double r) {
  x->tr = r;
  SDTEnvelope_updateRelease(x);
}

double SDTEnvelope_dsp(SDTEnvelope *x, double in) {
  double x0 = fabs(in);
  if (x0 > x->y1)
    x->y1 = x->b0a * x0 - x->a1a * x->y1;
  else
    x->y1 = x->b0r * x0 - x->a1r * x->y1;
  return x->y1;
};

//-------------------------------------------------------------------------------------//

struct SDTTwoPoles {
  double b0, a1, a2, y1, y2;
};

SDTTwoPoles *SDTTwoPoles_new() {
  SDTTwoPoles *x;

  x = (SDTTwoPoles *)malloc(sizeof(SDTTwoPoles));
  x->b0 = 1.0;
  x->a1 = 0.0;
  x->a2 = 0.0;
  x->y1 = 0.0;
  x->y2 = 0.0;
  return x;
}

void SDTTwoPoles_free(SDTTwoPoles *x) { free(x); }

void SDTTwoPoles_lowpass(SDTTwoPoles *x, double fc) {
  double d;

  d = -exp(-SDT_TWOPI * SDT_fclip(fc * SDT_timeStep, 0.0, 0.5));
  x->a1 = 2.0 * d;
  x->a2 = d * d;
  x->b0 = 1.0 + x->a2 + x->a1;
}

void SDTTwoPoles_highpass(SDTTwoPoles *x, double fc) {
  double d;

  d = exp(-SDT_TWOPI * (0.5 - SDT_fclip(fc * SDT_timeStep, 0.0, 0.5)));
  x->a1 = 2.0 * d;
  x->a2 = d * d;
  x->b0 = 1.0 + x->a2 - x->a1;
}

void SDTTwoPoles_resonant(SDTTwoPoles *x, double fc, double q) {
  double w, r;

  w = SDT_TWOPI * SDT_fclip(fc * SDT_timeStep, 0.0, 0.5);
  r = SDT_fclip(exp(-0.5 * w / q), 0.0, 0.9995);
  x->a1 = -2.0 * r * cos(w);
  x->a2 = r * r;
  x->b0 = (1.0 - r) * sqrt(1 - 2.0 * r * cos(2 * w) + r * r);
}

double SDTTwoPoles_dsp(SDTTwoPoles *x, double in) {
  double result;

  result = x->b0 * in - x->a1 * x->y1 - x->a2 * x->y2;
  x->y2 = x->y1;
  x->y1 = result;
  return result;
}

//-------------------------------------------------------------------------------------//

struct SDTBiquad {
  double *buf, *a0, *a1, *a2, *b0, *b1, *b2, f, w, cosw, sinw, *alpha;
  int nSections;
};

SDTBiquad *SDTBiquad_new(int nSections) {
  SDTBiquad *x;
  int i, n;

  n = 2 * nSections + 2;
  x = (SDTBiquad *)malloc(sizeof(SDTBiquad));
  x->buf = (double *)malloc(n * sizeof(double));
  x->a0 = (double *)malloc(nSections * sizeof(double));
  x->a1 = (double *)malloc(nSections * sizeof(double));
  x->a2 = (double *)malloc(nSections * sizeof(double));
  x->b0 = (double *)malloc(nSections * sizeof(double));
  x->b1 = (double *)malloc(nSections * sizeof(double));
  x->b2 = (double *)malloc(nSections * sizeof(double));
  x->alpha = (double *)malloc(nSections * sizeof(double));
  for (i = 0; i < n; i++) {
    x->buf[i] = 0.0;
  }
  for (i = 0; i < nSections; i++) {
    x->a0[i] = 1.0;
    x->a1[i] = 0.0;
    x->a2[i] = 0.0;
    x->b0[i] = 1.0;
    x->b1[i] = 0.0;
    x->b2[i] = 0.0;
    x->alpha[i] = 1.0;
  }
  x->nSections = nSections;

  return x;
}

void SDTBiquad_free(SDTBiquad *x) {
  free(x->buf);
  free(x->a0);
  free(x->a1);
  free(x->a2);
  free(x->b0);
  free(x->b1);
  free(x->b2);
  free(x->alpha);
  free(x);
}

SDT_DEFINE_HASHMAP(SDT_BIQUAD, 59)

int SDTBiquad_getNSections(const SDTBiquad *x) { return x->nSections; }

#define SDT_BIQUAD_ARRAYS(A) \
  A(a0)                      \
  A(a1)                      \
  A(a2)                      \
  A(b0)                      \
  A(b1)                      \
  A(b2)                      \
  A(alpha)

#define SDT_BIQUAD_COPY_ARRAY(F)                          \
  free(dest->F);                                          \
  dest->F = (double *)malloc(nSections * sizeof(double)); \
  for (unsigned int i = 0; i < nSections; i++) dest->F[i] = src->F[i];

SDTBiquad *SDTBiquad_copy(SDTBiquad *dest, const SDTBiquad *src) {
  int nSections = SDTBiquad_getNSections(src);
  SDT_BIQUAD_ARRAYS(SDT_BIQUAD_COPY_ARRAY)

  int n = 2 * nSections + 2;
  free(dest->buf);
  dest->buf = calloc(n, sizeof(double));
  dest->nSections = nSections;
  return dest;
}

#define SDT_BIQUAD_PUSH_ARRAY(F)                      \
  json_value *a_##F = json_array_new(nSections);      \
  for (unsigned int i = 0; i < nSections; i++)        \
    json_array_push(a_##F, json_double_new(x->F[i])); \
  json_object_push(obj, #F, a_##F);

json_value *SDTBiquad_toJSON(const SDTBiquad *x) {
  int nSections = SDTBiquad_getNSections(x);
  json_value *obj = json_object_new(0);

  json_object_push(obj, "nSections", json_integer_new(nSections));
  SDT_BIQUAD_ARRAYS(SDT_BIQUAD_PUSH_ARRAY)
  return obj;
}

#define SDT_BIQUAD_PULL_ARRAY(F)                                               \
  v = SDTJSON_object_get_by_key(x, #F);                                        \
  for (unsigned int i = 0;                                                     \
       v && (v->type == json_array) && i < nSections && i < v->u.array.length; \
       ++i) {                                                                  \
    const json_value *w = v->u.array.values[i];                                \
    y->F[i] = (w && (w->type == json_double)) ? w->u.dbl : 0.0;                \
  }

SDTBiquad *SDTBiquad_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;
  const json_value *v = SDTJSON_object_get_by_key(x, "nSections");
  int nSections = (v && (v->type == json_integer)) ? v->u.integer : 1;
  SDTBiquad *y = SDTBiquad_new(nSections);

  SDT_BIQUAD_ARRAYS(SDT_BIQUAD_PULL_ARRAY)
  return y;
}

void SDTBiquad_common(SDTBiquad *x, int i, double fc, double q) {
  x->w = 2.0 * SDT_PI * fc * SDT_timeStep;
  x->cosw = cos(x->w);
  x->sinw = sin(x->w);
  x->alpha[i] = x->sinw / (2.0 * q);
}

void SDTBiquad_butterworthLP(SDTBiquad *x, double fc) {
  double q;
  int i;

  for (i = 0; i < x->nSections; i++) {
    q = 1.0 / (2.0 * cos(SDT_PI * (i + 0.5) / (2 * x->nSections)));
    SDTBiquad_common(x, i, fc, q);
    x->a0[i] = 1.0 + x->alpha[i];
    x->a1[i] = (-2.0 * x->cosw) / x->a0[i];
    x->a2[i] = (1.0 - x->alpha[i]) / x->a0[i];
    x->b0[i] = (0.5 - 0.5 * x->cosw) / x->a0[i];
    x->b1[i] = (1.0 - x->cosw) / x->a0[i];
    x->b2[i] = x->b0[i];
  }
}

void SDTBiquad_butterworthHP(SDTBiquad *x, double fc) {
  double q;
  int i;

  for (i = 0; i < x->nSections; i++) {
    q = 1.0 / (2.0 * cos(SDT_PI * (i + 0.5) / (2 * x->nSections)));
    SDTBiquad_common(x, i, fc, q);
    x->a0[i] = 1.0 + x->alpha[i];
    x->a1[i] = (-2.0 * x->cosw) / x->a0[i];
    x->a2[i] = (1.0 - x->alpha[i]) / x->a0[i];
    x->b0[i] = (0.5 + 0.5 * x->cosw) / x->a0[i];
    x->b1[i] = (-1.0 - x->cosw) / x->a0[i];
    x->b2[i] = x->b0[i];
  }
}

void SDTBiquad_butterworthAP(SDTBiquad *x, double fc) {
  double q;
  int i;

  for (i = 0; i < x->nSections; i++) {
    q = 1.0 / (2.0 * cos(SDT_PI * (i + 0.5) / (2 * x->nSections)));
    SDTBiquad_common(x, i, fc, q);
    x->a0[i] = 1.0 + x->alpha[i];
    x->a1[i] = (-2.0 * x->cosw) / x->a0[i];
    x->a2[i] = (1.0 - x->alpha[i]) / x->a0[i];
    x->b0[i] = x->a2[i];
    x->b1[i] = x->a1[i];
    x->b2[i] = 1.0;
  }
}

void SDTBiquad_linkwitzRileyLP(SDTBiquad *x, double fc) {
  double q;
  int i, j;

  for (i = 0; i < x->nSections / 2; i++) {
    j = i + x->nSections / 2;
    q = 1.0 / (2.0 * cos(SDT_PI * (i + 0.5) / x->nSections));
    SDTBiquad_common(x, i, fc, q);
    SDTBiquad_common(x, j, fc, q);
    x->a0[i] = x->a0[j] = 1.0 + x->alpha[i];
    x->a1[i] = x->a1[j] = (-2.0 * x->cosw) / x->a0[i];
    x->a2[i] = x->a2[j] = (1.0 - x->alpha[i]) / x->a0[i];
    x->b0[i] = x->b0[j] = (0.5 - 0.5 * x->cosw) / x->a0[i];
    x->b1[i] = x->b1[j] = (1.0 - x->cosw) / x->a0[i];
    x->b2[i] = x->b2[j] = x->b0[i];
  }
}

void SDTBiquad_linkwitzRileyHP(SDTBiquad *x, double fc) {
  double q;
  int i, j;

  for (i = 0; i < x->nSections / 2; i++) {
    j = i + x->nSections / 2;
    q = 1.0 / (2.0 * cos(SDT_PI * (i + 0.5) / x->nSections));
    SDTBiquad_common(x, i, fc, q);
    SDTBiquad_common(x, j, fc, q);
    x->a0[i] = x->a0[j] = 1.0 + x->alpha[i];
    x->a1[i] = x->a1[j] = (-2.0 * x->cosw) / x->a0[i];
    x->a2[i] = x->a2[j] = (1.0 - x->alpha[i]) / x->a0[i];
    x->b0[i] = x->b0[j] = (0.5 + 0.5 * x->cosw) / x->a0[i];
    x->b1[i] = x->b1[j] = (-1.0 - x->cosw) / x->a0[i];
    x->b2[i] = x->b2[j] = x->b0[i];
  }
}

double SDTBiquad_dsp(SDTBiquad *x, double in) {
  double x0, y0;
  int i, j;

  y0 = in;
  for (i = 0; i < x->nSections; i++) {
    j = 2 * i;
    x0 = y0;
    y0 = x->b0[i] * x0 + x->b1[i] * x->buf[j] + x->b2[i] * x->buf[j + 1] -
         x->a1[i] * x->buf[j + 2] - x->a2[i] * x->buf[j + 3];
    x->buf[j + 1] = x->buf[j];
    x->buf[j] = x0;
  }
  j = 2 * i;
  x->buf[j + 1] = x->buf[j];
  x->buf[j] = y0;
  return y0;
}

//-------------------------------------------------------------------------------------//

struct SDTAverage {
  double *buf, sum;
  long size, window, curr, last;
};

SDTAverage *SDTAverage_new(long size) {
  SDTAverage *x;
  long i;

  if (size < 1) size = 1;
  x = (SDTAverage *)malloc(sizeof(SDTAverage));
  x->buf = (double *)malloc(size * sizeof(double));
  for (i = 0; i < size; i++) {
    x->buf[i] = 0.0;
  }
  x->sum = 0.0;
  x->size = size;
  x->window = size;
  x->curr = 0;
  x->last = 0;
  return x;
}

void SDTAverage_free(SDTAverage *x) {
  free(x->buf);
  free(x);
}

void SDTAverage_setWindow(SDTAverage *x, unsigned int i) {
  int j, k;

  i = SDT_clip(i, 1, x->size);
  for (j = i; j > x->window; j--) {
    k = (x->curr + x->size - j) % x->size;
    x->sum += x->buf[k];
  }
  for (j = x->window; j < i; j++) {
    k = (x->curr + x->size - j) % x->size;
    x->sum -= x->buf[k];
  }
  x->window = i;
  x->last = (x->curr + x->size - i) % x->size;
}

double SDTAverage_dsp(SDTAverage *x, double in) {
  x->sum -= x->buf[x->last];
  x->buf[x->curr] = in;
  x->sum += x->buf[x->curr];
  x->curr = (x->curr + 1) % x->size;
  x->last = (x->last + 1) % x->size;
  return x->sum / x->window;
}

//-------------------------------------------------------------------------------------//

struct SDTDelay {
  SDTAllPass *filters[2];
  double *buf, fade[16], feedback;
  long size, head, read[2], delay;
  int count, curr;
};

SDTDelay *SDTDelay_new(long maxDelay) {
  SDTDelay *x;
  long i;

  if (maxDelay < 1) maxDelay = 1;
  x = (SDTDelay *)malloc(sizeof(SDTDelay));
  x->filters[0] = SDTAllPass_new();
  x->filters[1] = SDTAllPass_new();
  x->buf = (double *)malloc(maxDelay * sizeof(double));
  for (i = 0; i < maxDelay; i++) {
    x->buf[i] = 0.0;
  }
  for (i = 0; i < 16; i++) {
    x->fade[i] = i < 5 ? 0.0 : 0.1 * (i - 5.0);
  }
  x->feedback = 0.0;
  x->delay = 0;
  x->size = maxDelay;
  x->head = 0;
  x->read[0] = 0;
  x->read[1] = 0;
  x->count = 0;
  x->curr = 0;
  return x;
}

void SDTDelay_free(SDTDelay *x) {
  SDTAllPass_free(x->filters[0]);
  SDTAllPass_free(x->filters[1]);
  free(x->buf);
  free(x);
}

void SDTDelay_clear(SDTDelay *x) {
  long i;

  for (i = 0; i < x->size; i++) {
    x->buf[i] = 0.0;
  }
  x->head = 0;
}

long SDTDelay_getMaxDelay(const SDTDelay *x) { return x->size; }

double SDTDelay_getDelay(const SDTDelay *x) {
  // Add 0.618 for compatibility with setter
  return x->delay + 0.618;
}

void SDTDelay_setDelay(SDTDelay *x, double f) {
  double d;
  f = SDT_fclip(f, 0.618, x->size);
  x->delay = f - 0.618;
  d = f - x->delay;
  x->feedback = (1.0 - d) / (1.0 + d);
}

double SDTDelay_dsp(SDTDelay *x, double in) {
  double yi, yj, gi, gj, out;
  long ri, rj;
  int i, j;

  x->buf[x->head] = in;
  if (x->count == 0) {
    x->curr ^= 1;
    x->read[x->curr] = (x->size + x->head - x->delay) % x->size;
    SDTAllPass_setFeedback(x->filters[x->curr], x->feedback);
  }
  i = x->curr;
  j = i ^ 1;
  ri = x->read[i];
  rj = x->read[j];
  yi = SDTAllPass_dsp(x->filters[i], x->buf[ri]);
  yj = SDTAllPass_dsp(x->filters[j], x->buf[rj]);
  gi = x->fade[x->count];
  gj = 1.0 - gi;
  out = gi * yi + gj * yj;
  x->head = (x->head + 1) % x->size;
  x->read[i] = (ri + 1) % x->size;
  x->read[j] = (rj + 1) % x->size;
  x->count = (x->count + 1) % 16;
  return out;
}

//-------------------------------------------------------------------------------------//

struct SDTComb {
  SDTDelay *xDelay, *yDelay;
  double xGain, yGain, out;
};

SDTComb *SDTComb_new(long maxXDelay, long maxYDelay) {
  SDTComb *x;

  x = (SDTComb *)malloc(sizeof(SDTComb));
  x->xDelay = SDTDelay_new(maxXDelay);
  x->yDelay = SDTDelay_new(maxYDelay);
  x->xGain = 0.0;
  x->yGain = 0.0;
  x->out = 0.0;
  return x;
}

void SDTComb_free(SDTComb *x) {
  SDTDelay_free(x->xDelay);
  SDTDelay_free(x->yDelay);
  free(x);
}

long SDTComb_getMaxXDelay(const SDTComb *x) {
  return SDTDelay_getMaxDelay(x->xDelay);
}

long SDTComb_getMaxYDelay(const SDTComb *x) {
  return SDTDelay_getMaxDelay(x->yDelay);
}

void SDTComb_setXDelay(SDTComb *x, double f) {
  SDTDelay_setDelay(x->xDelay, f);
}

void SDTComb_setYDelay(SDTComb *x, double f) {
  SDTDelay_setDelay(x->yDelay, f);
}

void SDTComb_setXYDelay(SDTComb *x, double f) {
  SDTDelay_setDelay(x->xDelay, f);
  SDTDelay_setDelay(x->yDelay, f);
}

void SDTComb_setXGain(SDTComb *x, double f) {
  x->xGain = SDT_fclip(f, -1.0, 1.0);
}

void SDTComb_setYGain(SDTComb *x, double f) {
  x->yGain = SDT_fclip(f, -1.0, 1.0);
}

void SDTComb_setXYGain(SDTComb *x, double f) {
  x->xGain = SDT_fclip(f, -1.0, 1.0);
  x->yGain = SDT_fclip(f, -1.0, 1.0);
}

double SDTComb_dsp(SDTComb *x, double in) {
  double xOut, yOut;

  xOut = SDTDelay_dsp(x->xDelay, in);
  yOut = SDTDelay_dsp(x->yDelay, x->out);
  x->out = in + x->xGain * xOut + x->yGain * yOut;
  return x->out;
}

//-------------------------------------------------------------------------------------//

struct SDTWaveguide {
  SDTDelay *fwdDelay, *revDelay;
  double fwdFeedGain, revFeedGain, fwdThruGain, revThruGain, fwdIn, fwdFeed,
      fwdThru, revIn, revFeed, revThru;
};

SDTWaveguide *SDTWaveguide_new(int maxDelay) {
  SDTWaveguide *x;

  x = (SDTWaveguide *)malloc(sizeof(SDTWaveguide));
  x->fwdDelay = SDTDelay_new(maxDelay);
  x->revDelay = SDTDelay_new(maxDelay);
  x->fwdFeedGain = 0.0;
  x->revFeedGain = 0.0;
  x->fwdThruGain = 1.0;
  x->revThruGain = 1.0;
  x->fwdIn = 0.0;
  x->fwdFeed = 0.0;
  x->fwdThru = 0.0;
  x->revIn = 0.0;
  x->revFeed = 0.0;
  x->revThru = 0.0;
  return x;
}

void SDTWaveguide_free(SDTWaveguide *x) {
  SDTDelay_free(x->fwdDelay);
  SDTDelay_free(x->revDelay);
  free(x);
}

int SDTWaveguide_getMaxDelay(const SDTWaveguide *x) {
  return SDTDelay_getMaxDelay(x->fwdDelay);
}

double SDTWaveguide_getDelay(const SDTWaveguide *x) {
  return SDTDelay_getDelay(x->fwdDelay);
}

double SDTWaveguide_getFwdOut(SDTWaveguide *x) { return x->fwdThru; }

double SDTWaveguide_getRevOut(SDTWaveguide *x) { return x->revThru; }

double SDTWaveguide_getRevFeedback(const SDTWaveguide *x) {
  return x->revFeedGain;
}

double SDTWaveguide_getFwdFeedback(const SDTWaveguide *x) {
  return x->fwdFeedGain;
}

void SDTWaveguide_setDelay(SDTWaveguide *x, double f) {
  SDTDelay_setDelay(x->fwdDelay, f);
  SDTDelay_setDelay(x->revDelay, f);
}

void SDTWaveguide_setFwdFeedback(SDTWaveguide *x, double f) {
  x->fwdFeedGain = SDT_fclip(f, -1.0, 1.0);
  x->fwdThruGain = 1.0 - fabs(x->fwdFeedGain);
}

void SDTWaveguide_setRevFeedback(SDTWaveguide *x, double f) {
  x->revFeedGain = SDT_fclip(f, -1.0, 1.0);
  x->revThruGain = 1.0 - fabs(x->revFeedGain);
}

void SDTWaveguide_dsp(SDTWaveguide *x, double fwdIn, double revIn) {
  x->fwdIn = fwdIn + x->revFeedGain * x->revFeed;
  x->revIn = revIn + x->fwdFeedGain * x->fwdFeed;
  x->fwdFeed = SDTDelay_dsp(x->fwdDelay, x->fwdIn);
  x->revFeed = SDTDelay_dsp(x->revDelay, x->revIn);
  x->fwdThru = x->fwdThruGain * x->fwdFeed;
  x->revThru = x->revThruGain * x->revFeed;
}

/* Upstream source: src/SDTGases.c */
#line 1 "src/SDTGases.c"

/* Upstream source: src/SDTGases.h */
#line 1 "src/SDTGases.h"

/* Already included: src/SDTCommonMacros.h */

#line 1 "src/SDTGases.h"


/* Already included: src/SDTJSON.h */

#line 2 "src/SDTGases.h"


/** @file SDTGases.h
@defgroup gases SDTGases.h: Air turbulence and explosions
Physical models to simulate wooshes, wind gusts and howls, helicopter rotors and
so on. A gas flowing in a more or less constant direction usually doesn't make
any sound by itself, its pressure variations being too slow to fall into the
audible range. Nevertheless, objects obstructing the air flow are likely to
cause turbulence at much higher frequencies, and therefore they do make sounds.
Heavily inspired by the work of Andy Farnell in his book "Designing Sound",
these models render chaotic turbulences through filtered random noise.

This module also includes the simulation of powerful explosions,
as well as objects travelling at supersonic speed
such as rifle bullets or cracking whip tails.
All these phenomena create shock waves,
namely a sudden peak in pressure followed by a negative expansion tail.
Although being highly impulsive events, explosions also generate turbulence and
other kinds of chaotic scattering which yield complex acoustic textures and have
a direct effect on the resulting sound. The SDT explosion model uses a
Friedlander waveform to render the impulsive part, and a Feedback Delay Network
reverb to simulate scattering.
@{ */

#ifndef SDT_GASES_H
#define SDT_GASES_H

#ifdef __cplusplus
extern "C" {
#endif

/** @defgroup windflow Turbulence against solid objects
One of the possible sources of turbulence is the impact on a large solid
surface. In this case, turbulence is generated due to the impact of the air
molecules on the surface and to their random change of direction caused by the
irregularities of the surface itself. The resulting sound is modeled through a
bandpass-filtered white noise generator. The center frequency and bandwidth of
the filter are empirically set to fixed values, while the resulting output is
modulated in amplitude according to the velocity of the air flow.
@{ */

/** @brief Opaque data structure for a windflow object */
typedef struct SDTWindFlow SDTWindFlow;

/** @brief Object constructor.
@return Pointer to the new instance */
extern SDTWindFlow *SDTWindFlow_new();

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTWindFlow_free(SDTWindFlow *x);

/** @brief Deep-copies a windflow
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTWindFlow *SDTWindFlow_copy(SDTWindFlow *dest, const SDTWindFlow *src,
                                     unsigned char unsafe);

/** @brief Registers a windflow into the windflows list with a unique ID.
@param[in] x WindFlow instance to register
@param[in] key Unique ID assigned to the windflow instance */
extern int SDT_registerWindFlow(SDTWindFlow *x, const char *key);

/** @brief Queries the windflows list by its unique ID. If a windflow with the
ID is present, a pointer to the windflow is returned. Otherwise, a NULL pointer
is returned.
@param[in] key Unique ID assigned to the WindFlow instance
@return WindFlow instance pointer */
extern SDTWindFlow *SDT_getWindFlow(const char *key);

/** @brief Unregisters a windflow from the windflows list. If a windflow with
the given ID is present, it is unregistered from the list.
@param[in] key Unique ID of the WindFlow instance to unregister */
extern int SDT_unregisterWindFlow(const char *key);

/** @brief Represent a windflow as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTWindFlow_toJSON(const SDTWindFlow *x);

/** @brief Initialize a windflow from a JSON object.
@param[in] x JSON object
@return Pointer to the instance */
extern SDTWindFlow *SDTWindFlow_fromJSON(const json_value *x);

/** @brief Set parameters of a windflow from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTWindFlow *SDTWindFlow_setParams(SDTWindFlow *x, const json_value *j,
                                          unsigned char unsafe);

/** @brief DEPRECATED: Use #SDTWindFlow_update, instead */
extern void SDTWindFlow_setFilters(SDTWindFlow *x) __attribute__((
    deprecated("SDTWindFlow_setFilters() has been renamed SDTWindFlow_update() "
               "to be consistent with other types in the SDT library.")));

/** @brief Update filter coefficients.
Should be always called after changing the sampling rate.
@param[in] x Pointer to a SDTWindFlow instance */
extern void SDTWindFlow_update(SDTWindFlow *x);

/** @brief Gets the wind speed.
@return Wind speed */
extern double SDTWindFlow_getWindSpeed(const SDTWindFlow *x);

/** @brief Sets the wind speed.
@param[in] x Pointer to a SDTWindFlow instance
@param[in] f Wind speed [0,1] */
extern void SDTWindFlow_setWindSpeed(SDTWindFlow *x, double f);

/** @brief Signal processing routine.
Call this function at sample rate to synthesize a wind turbulence sound.
@return Computed audio sample */
extern double SDTWindFlow_dsp(SDTWindFlow *x);

/** @} */

/** @defgroup windcavity Turbulence through hollow cavities
Hollow objects such as pipes, valves, tunnels and doorways
force the air moving inside them to oscillate at their resonant frequencies,
which depend on the size and shape of the cavity itself.
Different modes of resonance can be excited, in a more or less noticeable way,
depending on the speed of the air flowing inside the tube.
For each mode of resonance there is an optimal speed,
which makes the air inside the tube resonate the most.
As the speed increases, resonance gets weaker and weaker
until it breaks up into the next harmonic.
Sound waves trapped in a cylindrical cavity can be effectively simulated using
a simple comb filter, namely a delay line with feedback.
The different excitation of the various harmonics is modeled by a resonant
bandpass filter with a high Q factor, therefore with a narrow band and a high
resonance.
@{ */

/** @brief Opaque data structure for a hollow cavity object */
typedef struct SDTWindCavity SDTWindCavity;

#define SDT_WINDCAVITY_MAXDELAY_DEFAULT 48000

/** @brief Object constructor.
@param[in] maxDelay Size of the comb filter buffer, in samples.
@return Pointer to the new instance */
extern SDTWindCavity *SDTWindCavity_new(int maxDelay);

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTWindCavity_free(SDTWindCavity *x);

/** @brief Deep-copies a windcavity
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTWindCavity *SDTWindCavity_copy(SDTWindCavity *dest,
                                         const SDTWindCavity *src,
                                         unsigned char unsafe);

/** @brief Registers a windcavity into the windcavities list with
a unique ID.
@param[in] x WindCavity process instance to register
@param[in] key Unique ID assigned to the windcavity instance
@return Zero on success, otherwise one */
extern int SDT_registerWindCavity(SDTWindCavity *x, const char *key);

/** @brief Queries the windcavities list by its unique ID.
If a windcavity with the ID is present, a pointer to the windcavity is returned.
Otherwise, a NULL pointer is returned.
@param[in] key Unique ID assigned to the windcavity instance
@return WindCavity process instance pointer */
extern SDTWindCavity *SDT_getWindCavity(const char *key);

/** @brief Unregisters a windcavity from the windcavities list. If a windcavity
with the given ID is present, it is unregistered from the list.
@param[in] key Unique ID of the windcavity instance to unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterWindCavity(const char *key);

/** @brief Gets the size of the comb filter.
@return Size of the comb filter buffer, in samples. */
extern int SDTWindCavity_getMaxDelay(const SDTWindCavity *x);

/** @brief Gets the length of the cavity.
@return Length of the cavity, in m */
extern double SDTWindCavity_getLength(const SDTWindCavity *x);

/** @brief Gets the diameter of the cavity.
@return Diameter of the cavity, in m */
extern double SDTWindCavity_getDiameter(const SDTWindCavity *x);

/** @brief Gets the wind speed.
@return Wind speed */
extern double SDTWindCavity_getWindSpeed(const SDTWindCavity *x);

/** @brief Represent a windcavity as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTWindCavity_toJSON(const SDTWindCavity *x);

/** @brief Initialize a windcavity from a JSON object.
@param[in] x JSON object
@return Pointer to the instance */
extern SDTWindCavity *SDTWindCavity_fromJSON(const json_value *x);

/** @brief Set parameters of a windcavity from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTWindCavity *SDTWindCavity_setParams(SDTWindCavity *x,
                                              const json_value *j,
                                              unsigned char unsafe);

/** @brief Sets the size of the comb filter.
@param[in] f Size of the comb filter buffer, in samples. */
extern void SDTWindCavity_setMaxDelay(SDTWindCavity *x, int f);

/** @brief Sets the length of the cavity.
@param[in] f Length of the cavity, in m */
extern void SDTWindCavity_setLength(SDTWindCavity *x, double f);

/** @brief Sets the diameter of the cavity.
@param[in] f Diameter of the cavity, in m */
extern void SDTWindCavity_setDiameter(SDTWindCavity *x, double f);

/** @brief Sets the wind speed.
@param[in] f Wind speed, [0,1] */
extern void SDTWindCavity_setWindSpeed(SDTWindCavity *x, double f);

/** @brief Signal processing routine.
Call this function at sample rate to synthesize wind through a cavity.
@return Computed audio sample */
extern double SDTWindCavity_dsp(SDTWindCavity *x);

/** @} */

/** @defgroup windkarman Turbulence across thin objects
An air flow hitting a thin object, such as a tree branch or a suspended wire,
produces a singing or howling sound caused by a phenomenon known as Karman
vortex street. This particular kind of turbulence is a repeating pattern of
swirling vortices caused by the unsteady separation of flow of a fluid around
the object. Karman vortex streets are modeled by white noise, passing through a
bandpass filter with narrow bandwidth and high resonance.
@{ */

/** @brief Opaque data structure for a thin obstacle object */
typedef struct SDTWindKarman SDTWindKarman;

/** @brief Object constructor.
@return Pointer to the new instance */
extern SDTWindKarman *SDTWindKarman_new();

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTWindKarman_free(SDTWindKarman *x);

/** @brief Deep-copies a windkarman object
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTWindKarman *SDTWindKarman_copy(SDTWindKarman *dest,
                                         const SDTWindKarman *src,
                                         unsigned char unsafe);

/** @brief Registers a windkarman object into the windkarman objects list with
a unique ID.
@param[in] x WindKarman process instance to register
@param[in] key Unique ID assigned to the windkarman object instance
@return Zero on success, otherwise one */
extern int SDT_registerWindKarman(SDTWindKarman *x, const char *key);

/** @brief Queries the windkarman objects list by its unique ID.
If a windkarman object with the ID is present, a pointer to the windkarman
object is returned. Otherwise, a NULL pointer is returned.
@param[in] key Unique ID assigned to the windkarman object instance
@return WindKarman process instance pointer */
extern SDTWindKarman *SDT_getWindKarman(const char *key);

/** @brief Unregisters a windkarman object from the windkarman objects list. If
a windkarman object with the given ID is present, it is unregistered from the
list.
@param[in] key Unique ID of the WindKarman instance to unregister */
extern int SDT_unregisterWindKarman(const char *key);

/** @brief Gets the diameter of the object.
@return Diameter of the object, in m */
extern double SDTWindKarman_getDiameter(const SDTWindKarman *x);

/** @brief Gets the wind speed.
@return Wind speed */
extern double SDTWindKarman_getWindSpeed(const SDTWindKarman *x);

/** @brief Represent a windkarman object as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTWindKarman_toJSON(const SDTWindKarman *x);

/** @brief Initialize a windkarman object from a JSON object.
@param[in] x JSON object
@return Pointer to the instance */
extern SDTWindKarman *SDTWindKarman_fromJSON(const json_value *x);

/** @brief Set parameters of a windkarman object from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTWindKarman *SDTWindKarman_setParams(SDTWindKarman *x,
                                              const json_value *j,
                                              unsigned char unsafe);

/** @brief Sets the diameter of the object.
@param[in] f Diameter of the object, in m. Works best with very small values (<
0.1) */
extern void SDTWindKarman_setDiameter(SDTWindKarman *x, double f);

/** @brief Sets the wind speed.
@param[in] f Wind speed, [0,1] */
extern void SDTWindKarman_setWindSpeed(SDTWindKarman *x, double f);

/** @brief Signal processing routine.
Call this function at sample rate to synthesize wind blowing against a thin
object.
@return Computed audio sample */
extern double SDTWindKarman_dsp(SDTWindKarman *x);

/** @} */

/**
@defgroup explosions Supersonic explosions
Powerful explosions, as well as objects travelling at supersonic speed
such as rifle bullets or cracking whip tails.
@{ */

/** @brief Opaque data structure for an explosion object */
typedef struct SDTExplosion SDTExplosion;

#define SDT_EXPLOSION_MAX_SCATTER_DEFAULT 44100
#define SDT_EXPLOSION_MAX_DELAY_DEFAULT 441000

/** @brief Object constructor.
@param[in] maxScatter Maximum scattering time, in samples
@param[in] maxDelay Maximum delay between explosion and sound, in samples
@return Pointer to the new instance */
extern SDTExplosion *SDTExplosion_new(long maxScatter, long maxDelay);

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTExplosion_free(SDTExplosion *x);

/** @brief Deep-copies an explosion
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTExplosion *SDTExplosion_copy(SDTExplosion *dest,
                                       const SDTExplosion *src,
                                       unsigned char unsafe);

/** @brief Registers an explosion into the explosions list with
a unique ID.
@param[in] x Explosion process instance to register
@param[in] key Unique ID assigned to the explosion instance
@return Zero on success, otherwise one */
extern int SDT_registerExplosion(SDTExplosion *x, const char *key);

/** @brief Queries the explosions list by its unique ID.
If an explosion with the ID is present, a pointer to the explosion is returned.
Otherwise, a NULL pointer is returned.
@param[in] key Unique ID assigned to the explosion instance
@return Explosion process instance pointer */
extern SDTExplosion *SDT_getExplosion(const char *key);

/** @brief Unregisters an explosion from the explosions list. If an explosion
with the given ID is present, it is unregistered from the list.
@param[in] key Unique ID of the explosion instance to unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterExplosion(const char *key);

/** @brief Represent an explosion as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTExplosion_toJSON(const SDTExplosion *x);

/** @brief Initialize an explosion from a JSON object.
@param[in] x JSON object
@return Pointer to the instance */
extern SDTExplosion *SDTExplosion_fromJSON(const json_value *x);

/** @brief Set parameters of an explosion from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTExplosion *SDTExplosion_setParams(SDTExplosion *x,
                                            const json_value *j,
                                            unsigned char unsafe);

/** @brief Gets the maximum scattering time
@param[in] x Pointer to the instance
@return Maximum scattering time, in samples */
extern long SDTExplosion_getMaxScatter(const SDTExplosion *x);

/** @brief Gets the maximum delay between explosion and sound.
@param[in] x Pointer to the instance
@return Maximum delay between explosion and sound, in samples */
extern long SDTExplosion_getMaxDelay(const SDTExplosion *x);

/** @brief Gets the duration of the initial spike.
@param[in] x Pointer to the instance
@return Blast time, in s */
extern double SDTExplosion_getBlastTime(const SDTExplosion *x);

/** @brief Gets the duration of the scattering.
@param[in] x Pointer to the instance
@return Scattering time, in s */
extern double SDTExplosion_getScatterTime(const SDTExplosion *x);

/** @brief Gets the balance between initial spike and successive scattering.
@param[in] x Pointer to the instance
@return Amount of scattering, [0,1] */
extern double SDTExplosion_getDispersion(const SDTExplosion *x);

/** @brief Gets the distance of the listener from the explosion.
@param[in] x Pointer to the instance
@return Distance between explosion and listener, in m */
extern double SDTExplosion_getDistance(const SDTExplosion *x);

/** @brief Gets the propagation velocity of the shockwave.
@param[in] x Pointer to the instance
@return Propagation velocity of the shockwave, in m/s */
extern double SDTExplosion_getWaveSpeed(const SDTExplosion *x);

/** @brief Gets the propagation velocity of the blast wind.
@param[in] x Pointer to the instance
@return Propagation velocity of the blast wind, in m/s */
extern double SDTExplosion_getWindSpeed(const SDTExplosion *x);

/** @brief Sets the maximum scattering time
@param[in] f Maximum scattering time, in samples */
extern void SDTExplosion_setMaxScatter(SDTExplosion *x, long f);

/** @brief Sets the maximum delay between explosion and sound.
@param[in] f Maximum delay between explosion and sound, in samples */
extern void SDTExplosion_setMaxDelay(SDTExplosion *x, long f);

/** @brief Sets the duration of the initial spike.
@param[in] f Blast time, in s */
extern void SDTExplosion_setBlastTime(SDTExplosion *x, double f);

/** @brief Sets the duration of the scattering.
@param[in] f Scattering time, in s */
extern void SDTExplosion_setScatterTime(SDTExplosion *x, double f);

/** @brief Sets the balance between initial spike and successive scattering.
@param[in] f Amount of scattering, [0,1] */
extern void SDTExplosion_setDispersion(SDTExplosion *x, double f);

/** @brief Sets the distance of the listener from the explosion.
@param[in] f Distance between explosion and listener, in m */
extern void SDTExplosion_setDistance(SDTExplosion *x, double f);

/** @brief Sets the propagation velocity of the shockwave.
@param[in] f Propagation velocity of the shockwave, in m/s */
extern void SDTExplosion_setWaveSpeed(SDTExplosion *x, double f);

/** @brief Sets the propagation velocity of the blast wind.
@param[in] f Propagation velocity of the blast wind, in m/s */
extern void SDTExplosion_setWindSpeed(SDTExplosion *x, double f);

/** @brief DEPRECATED: Use #SDTExplosion_trigger, instead */
extern void SDTExplosion_update(SDTExplosion *x) __attribute__((deprecated(
    "SDTExplosion_update() has been renamed SDTExplosion_trigger() "
    "to be consistent with other types in the SDT library and avoid "
    "confusion with the usual behaviour of SDT*_update() functions.")));

/** @brief Resets the internal state of the object
to the beginning of the explosion. */
extern void SDTExplosion_trigger(SDTExplosion *x);

/** @brief Signal processing routine.
Call this function at sample rate to synthesize an explosion sound.
@return Computed audio sample */
extern void SDTExplosion_dsp(SDTExplosion *x, double *outs);

/** @} */

#ifdef __cplusplus
};
#endif

#endif

/** @} */
#line 1 "src/SDTGases.c"


#include <math.h>
#include <stdlib.h>

/* Already included: src/SDTCommon.h */

#line 6 "src/SDTGases.c"


/* Already included: src/SDTEffects.h */

#line 7 "src/SDTGases.c"


/* Already included: src/SDTFilters.h */

#line 8 "src/SDTGases.c"


/* Already included: src/SDTOscillators.h */

#line 9 "src/SDTGases.c"


/* Already included: src/SDTStructs.h */

#line 10 "src/SDTGases.c"


struct SDTWindFlow {
  SDTTwoPoles *reso;
  double windSpeed;
};

SDTWindFlow *SDTWindFlow_new() {
  SDTWindFlow *x;

  x = (SDTWindFlow *)malloc(sizeof(SDTWindFlow));
  x->reso = SDTTwoPoles_new();
  x->windSpeed = 0.0;
  return x;
}

extern void SDTWindFlow_free(SDTWindFlow *x) {
  SDTTwoPoles_free(x->reso);
  free(x);
}

_SDT_COPY_FUNCTION(WindFlow)

_SDT_HASHMAP_FUNCTIONS(WindFlow)

json_value *SDTWindFlow_toJSON(const SDTWindFlow *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "windSpeed",
                   json_double_new(SDTWindFlow_getWindSpeed(x)));
  return obj;
}

SDTWindFlow *SDTWindFlow_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;
  SDTWindFlow *y = SDTWindFlow_new();
  return SDTWindFlow_setParams(y, x, 0);
}

SDTWindFlow *SDTWindFlow_setParams(SDTWindFlow *x, const json_value *j,
                                   unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_DOUBLE_FROM_JSON(WindFlow, x, j, WindSpeed, windSpeed);

  return x;
}

void SDTWindFlow_setFilters(SDTWindFlow *x) { SDTWindFlow_update(x); }

void SDTWindFlow_update(SDTWindFlow *x) {
  SDTTwoPoles_resonant(x->reso, 800.0, 1.0);
}

double SDTWindFlow_getWindSpeed(const SDTWindFlow *x) { return x->windSpeed; }

void SDTWindFlow_setWindSpeed(SDTWindFlow *x, double f) {
  x->windSpeed = SDT_fclip(f, -1.0, 1.0);
}

double SDTWindFlow_dsp(SDTWindFlow *x) {
  double out;

  out = x->windSpeed * SDT_whiteNoise();
  out = SDTTwoPoles_dsp(x->reso, out);
  return out;
}

//-------------------------------------------------------------------------------------//

struct SDTWindCavity {
  SDTComb *comb;
  SDTTwoPoles *reso;
  double length, diameter, windSpeed, harmonics, freq, delay;
};

void SDTWindCavity_updateGeometry(SDTWindCavity *x) {
  double gain;

  x->harmonics = x->length / x->diameter;
  x->freq = SDT_MACH1 / (2.0 * x->length + 1.6 * x->diameter);
  x->delay = SDT_sampleRate / x->freq;
  gain = 1.0 - SDT_fclip(x->diameter / x->length, 0.1, 1.0);
  SDTComb_setXDelay(x->comb, x->delay);
  SDTComb_setYDelay(x->comb, x->delay);
  SDTComb_setXGain(x->comb, gain);
  SDTComb_setYGain(x->comb, gain);
}

void SDTWindCavity_updateResonance(SDTWindCavity *x) {
  double q, fc;

  fc = x->freq * x->windSpeed * x->harmonics;
  q = 10.0 * x->windSpeed * x->harmonics;
  SDTTwoPoles_resonant(x->reso, fc, q);
}

SDTWindCavity *SDTWindCavity_new(int maxDelay) {
  SDTWindCavity *x;

  x = (SDTWindCavity *)calloc(1, sizeof(SDTWindCavity));
  x->comb = SDTComb_new(maxDelay, maxDelay);
  x->reso = SDTTwoPoles_new();
  x->length = 1.0;
  x->diameter = 1.0;
  SDTWindCavity_updateGeometry(x);
  SDTWindCavity_updateResonance(x);
  return x;
}

void SDTWindCavity_free(SDTWindCavity *x) {
  SDTComb_free(x->comb);
  SDTTwoPoles_free(x->reso);
  free(x);
}

void SDTWindCavity_setMaxDelay(SDTWindCavity *x, int f) {
  SDTComb_free(x->comb);
  x->comb = SDTComb_new(f, f);
}

_SDT_COPY_FUNCTION(WindCavity)

_SDT_HASHMAP_FUNCTIONS(WindCavity)

json_value *SDTWindCavity_toJSON(const SDTWindCavity *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "maxDelay",
                   json_integer_new(SDTWindCavity_getMaxDelay(x)));
  json_object_push(obj, "length", json_double_new(SDTWindCavity_getLength(x)));
  json_object_push(obj, "diameter",
                   json_double_new(SDTWindCavity_getDiameter(x)));
  json_object_push(obj, "windSpeed",
                   json_double_new(SDTWindCavity_getWindSpeed(x)));
  return obj;
}

SDTWindCavity *SDTWindCavity_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;

  unsigned int maxDelay = SDT_WINDCAVITY_MAXDELAY_DEFAULT;
  _SDT_GET_PARAM_FROM_JSON(maxDelay, x, maxDelay, integer);

  SDTWindCavity *y = SDTWindCavity_new(maxDelay);
  return SDTWindCavity_setParams(y, x, 0);
}

SDTWindCavity *SDTWindCavity_setParams(SDTWindCavity *x, const json_value *j,
                                       unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_UNSAFE_PARAM_FROM_JSON(WindCavity, x, j, MaxDelay, maxDelay, integer,
                                  unsafe);

  _SDT_SET_DOUBLE_FROM_JSON(WindCavity, x, j, Length, length);
  _SDT_SET_DOUBLE_FROM_JSON(WindCavity, x, j, Diameter, diameter);
  _SDT_SET_DOUBLE_FROM_JSON(WindCavity, x, j, WindSpeed, windSpeed);

  return x;
}

int SDTWindCavity_getMaxDelay(const SDTWindCavity *x) {
  return SDTComb_getMaxXDelay(x->comb);
}

double SDTWindCavity_getLength(const SDTWindCavity *x) { return x->length; }

double SDTWindCavity_getDiameter(const SDTWindCavity *x) { return x->diameter; }

double SDTWindCavity_getWindSpeed(const SDTWindCavity *x) {
  return x->windSpeed;
}

void SDTWindCavity_setLength(SDTWindCavity *x, double f) {
  x->length = fmax(SDT_MICRO, f);
  SDTWindCavity_updateGeometry(x);
  SDTWindCavity_updateResonance(x);
}

void SDTWindCavity_setDiameter(SDTWindCavity *x, double f) {
  x->diameter = fmax(SDT_MICRO, f);
  SDTWindCavity_updateGeometry(x);
  SDTWindCavity_updateResonance(x);
}

void SDTWindCavity_setWindSpeed(SDTWindCavity *x, double f) {
  x->windSpeed = SDT_fclip(f, 0.0, 1.0);
  SDTWindCavity_updateResonance(x);
}

double SDTWindCavity_dsp(SDTWindCavity *x) {
  double out;

  out = x->windSpeed * SDT_whiteNoise();
  out = SDTComb_dsp(x->comb, out);
  out = SDTTwoPoles_dsp(x->reso, out);
  return out;
}

//-------------------------------------------------------------------------------------//

struct SDTWindKarman {
  SDTTwoPoles *reso;
  double windSpeed, diameter;
};

void SDTWindKarman_updateResonance(SDTWindKarman *x) {
  double fc;

  fc = 8.0 * x->windSpeed / x->diameter;
  SDTTwoPoles_resonant(x->reso, fc, 30.0);
}

SDTWindKarman *SDTWindKarman_new() {
  SDTWindKarman *x;

  x = (SDTWindKarman *)calloc(1, sizeof(SDTWindKarman));
  x->reso = SDTTwoPoles_new();
  x->diameter = 0.001;
  SDTWindKarman_updateResonance(x);
  return x;
}

extern void SDTWindKarman_free(SDTWindKarman *x) {
  SDTTwoPoles_free(x->reso);
  free(x);
}

_SDT_COPY_FUNCTION(WindKarman)

_SDT_HASHMAP_FUNCTIONS(WindKarman)

json_value *SDTWindKarman_toJSON(const SDTWindKarman *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "diameter",
                   json_double_new(SDTWindKarman_getDiameter(x)));
  json_object_push(obj, "windSpeed",
                   json_double_new(SDTWindKarman_getWindSpeed(x)));
  return obj;
}

SDTWindKarman *SDTWindKarman_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;
  SDTWindKarman *y = SDTWindKarman_new();
  return SDTWindKarman_setParams(y, x, 0);
}

SDTWindKarman *SDTWindKarman_setParams(SDTWindKarman *x, const json_value *j,
                                       unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_DOUBLE_FROM_JSON(WindKarman, x, j, Diameter, diameter);
  _SDT_SET_DOUBLE_FROM_JSON(WindKarman, x, j, WindSpeed, windSpeed);

  return x;
}

double SDTWindKarman_getDiameter(const SDTWindKarman *x) { return x->diameter; }

double SDTWindKarman_getWindSpeed(const SDTWindKarman *x) {
  return x->windSpeed;
}

void SDTWindKarman_setDiameter(SDTWindKarman *x, double f) {
  x->diameter = fmax(SDT_MICRO, f);
  SDTWindKarman_updateResonance(x);
}

void SDTWindKarman_setWindSpeed(SDTWindKarman *x, double f) {
  x->windSpeed = SDT_fclip(f, 0.0, 1.0);
  SDTWindKarman_updateResonance(x);
}

double SDTWindKarman_dsp(SDTWindKarman *x) {
  double out;

  out = x->windSpeed * SDT_whiteNoise();
  out = SDTTwoPoles_dsp(x->reso, out);
  return out;
}

//-------------------------------------------------------------------------------------//

struct SDTExplosion {
  SDTReverb *scatter;
  SDTTwoPoles *wave, *wind;
  double *waveBuf, *windBuf, blastTime, scatterTime, dispersion, distance,
      waveSpeed, windSpeed, time;
  long i, waveDelay, windDelay, size;
};

SDTExplosion *SDTExplosion_new(long maxScatter, long maxDelay) {
  SDTExplosion *x;
  long i;

  x = (SDTExplosion *)malloc(sizeof(SDTExplosion));
  x->scatter = SDTReverb_new(maxScatter);
  x->wave = SDTTwoPoles_new();
  x->wind = SDTTwoPoles_new();
  x->waveBuf = (double *)malloc(maxDelay * sizeof(double));
  x->windBuf = (double *)malloc(maxDelay * sizeof(double));
  for (i = 0; i < maxDelay; i++) {
    x->waveBuf[i] = 0.0;
    x->windBuf[i] = 0.0;
  }
  x->blastTime = 0.0;
  x->scatterTime = 0.0;
  x->dispersion = 0.0;
  x->distance = 0.0;
  x->waveSpeed = 0.0;
  x->windSpeed = 0.0;
  x->time = 1000000.0;
  x->i = 0;
  x->waveDelay = 0;
  x->windDelay = 0;
  x->size = maxDelay;
  return x;
}

void SDTExplosion_free(SDTExplosion *x) {
  SDTReverb_free(x->scatter);
  SDTTwoPoles_free(x->wave);
  SDTTwoPoles_free(x->wind);
  free(x->waveBuf);
  free(x->windBuf);
  free(x);
}

void SDTExplosion_setMaxScatter(SDTExplosion *x, long f) {
  SDTReverb_free(x->scatter);
  x->scatter = SDTReverb_new(f);
}

void SDTExplosion_setMaxDelay(SDTExplosion *x, long f) {
  free(x->waveBuf);
  free(x->windBuf);
  x->waveBuf = calloc(f, sizeof(double));
  x->windBuf = calloc(f, sizeof(double));
  x->size = f;
}

_SDT_COPY_FUNCTION(Explosion)

_SDT_HASHMAP_FUNCTIONS(Explosion)

json_value *SDTExplosion_toJSON(const SDTExplosion *x) {
  json_value *obj = json_object_new(0);

  json_object_push(obj, "maxScatter",
                   json_integer_new(SDTExplosion_getMaxScatter(x)));
  json_object_push(obj, "maxDelay",
                   json_integer_new(SDTExplosion_getMaxDelay(x)));
  json_object_push(obj, "blastTime",
                   json_double_new(SDTExplosion_getBlastTime(x)));
  json_object_push(obj, "scatterTime",
                   json_double_new(SDTExplosion_getScatterTime(x)));
  json_object_push(obj, "dispersion",
                   json_double_new(SDTExplosion_getDispersion(x)));
  json_object_push(obj, "distance",
                   json_double_new(SDTExplosion_getDistance(x)));
  json_object_push(obj, "waveSpeed",
                   json_double_new(SDTExplosion_getWaveSpeed(x)));
  json_object_push(obj, "windSpeed",
                   json_double_new(SDTExplosion_getWindSpeed(x)));

  return obj;
}

SDTExplosion *SDTExplosion_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;

  unsigned int maxScatter = SDT_EXPLOSION_MAX_SCATTER_DEFAULT;
  _SDT_GET_PARAM_FROM_JSON(maxScatter, x, maxScatter, integer);
  unsigned int maxDelay = SDT_EXPLOSION_MAX_DELAY_DEFAULT;
  _SDT_GET_PARAM_FROM_JSON(maxDelay, x, maxDelay, integer);

  SDTExplosion *y = SDTExplosion_new(maxScatter, maxDelay);
  return SDTExplosion_setParams(y, x, 0);
}

SDTExplosion *SDTExplosion_setParams(SDTExplosion *x, const json_value *j,
                                     unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_UNSAFE_PARAM_FROM_JSON(Explosion, x, j, MaxScatter, maxScatter,
                                  integer, unsafe);
  _SDT_SET_UNSAFE_PARAM_FROM_JSON(Explosion, x, j, MaxDelay, maxDelay, integer,
                                  unsafe);

  _SDT_SET_DOUBLE_FROM_JSON(Explosion, x, j, BlastTime, blastTime);
  _SDT_SET_DOUBLE_FROM_JSON(Explosion, x, j, ScatterTime, scatterTime);
  _SDT_SET_DOUBLE_FROM_JSON(Explosion, x, j, Dispersion, dispersion);
  _SDT_SET_DOUBLE_FROM_JSON(Explosion, x, j, Distance, distance);
  _SDT_SET_DOUBLE_FROM_JSON(Explosion, x, j, WaveSpeed, waveSpeed);
  _SDT_SET_DOUBLE_FROM_JSON(Explosion, x, j, WindSpeed, windSpeed);

  return x;
}

long SDTExplosion_getMaxScatter(const SDTExplosion *x) {
  return SDTReverb_getMaxDelay(x->scatter);
}

long SDTExplosion_getMaxDelay(const SDTExplosion *x) { return x->size; }

double SDTExplosion_getBlastTime(const SDTExplosion *x) { return x->blastTime; }

double SDTExplosion_getScatterTime(const SDTExplosion *x) {
  return x->scatterTime;
}

double SDTExplosion_getDispersion(const SDTExplosion *x) {
  return x->dispersion;
}

double SDTExplosion_getDistance(const SDTExplosion *x) { return x->distance; }

double SDTExplosion_getWaveSpeed(const SDTExplosion *x) { return x->waveSpeed; }

double SDTExplosion_getWindSpeed(const SDTExplosion *x) { return x->windSpeed; }

void SDTExplosion_setBlastTime(SDTExplosion *x, double f) {
  x->blastTime = fmax(0.0, f);
}

void SDTExplosion_setScatterTime(SDTExplosion *x, double f) {
  x->scatterTime = fmax(0.0, f);
}

void SDTExplosion_setDispersion(SDTExplosion *x, double f) {
  x->dispersion = SDT_fclip(f, 0.0, 1.0);
}

void SDTExplosion_setDistance(SDTExplosion *x, double f) {
  x->distance = fmax(0.0, f);
}

void SDTExplosion_setWaveSpeed(SDTExplosion *x, double f) {
  x->waveSpeed = fmax(0.0, f);
}

void SDTExplosion_setWindSpeed(SDTExplosion *x, double f) {
  x->windSpeed = fmax(0.0, f);
}

void SDTExplosion_update(SDTExplosion *x) { SDTExplosion_trigger(x); }

void SDTExplosion_trigger(SDTExplosion *x) {
  SDTReverb_setXSize(x->scatter, 0.01 * SDT_MACH1 * x->scatterTime);
  SDTReverb_setYSize(x->scatter, 0.01 * SDT_MACH1 * x->scatterTime);
  SDTReverb_setZSize(x->scatter, 0.01 * SDT_MACH1 * x->scatterTime);
  SDTReverb_setRandomness(x->scatter, 1.0);
  SDTReverb_setTime(x->scatter, x->scatterTime);
  SDTReverb_setTime1k(x->scatter, 0.9 * x->scatterTime);
  SDTReverb_update(x->scatter);
  SDTTwoPoles_lowpass(x->wave, fmin(20000.0, 20000.0 / sqrt(x->distance)));
  SDTTwoPoles_resonant(x->wind, 800.0, 1.0);
  x->waveDelay = fmin(x->distance * SDT_sampleRate / x->waveSpeed, x->size);
  x->windDelay = fmin(x->distance * SDT_sampleRate / x->windSpeed, x->size);
  x->time = 0.0;
}

void SDTExplosion_dsp(SDTExplosion *x, double *outs) {
  double zeroCross, blast, scatter, wave, wind;
  long waveI, windI;

  zeroCross = x->blastTime == 0.0 ? 1.0 : x->time / x->blastTime;
  blast = exp(-zeroCross) * (1.0 - zeroCross);
  scatter = SDTReverb_dsp(x->scatter, blast);
  wave = SDTTwoPoles_dsp(
      x->wave, (1.0 - x->dispersion) * blast + x->dispersion * scatter);
  wind = SDTTwoPoles_dsp(x->wind, SDT_whiteNoise() * wave);

  if (x->waveDelay < x->size) {
    waveI = (x->i + x->waveDelay) % x->size;
    x->waveBuf[waveI] += wave;
  }
  if (x->windDelay < x->size) {
    windI = (x->i + x->windDelay) % x->size;
    x->windBuf[windI] += wind;
  }
  outs[0] = x->waveBuf[x->i];
  outs[1] = x->windBuf[x->i];
  x->waveBuf[x->i] = 0.0;
  x->windBuf[x->i] = 0.0;
  x->time += SDT_timeStep;
  x->i = (x->i + 1) % x->size;
}

/* Upstream source: src/SDTInteractors.c */
#line 1 "src/SDTInteractors.c"

/* Upstream source: src/SDTInteractors.h */
#line 1 "src/SDTInteractors.h"

/* Already included: src/SDTJSON.h */

#line 1 "src/SDTInteractors.h"


/* Upstream source: src/SDTResonators.h */
#line 1 "src/SDTResonators.h"

/* Already included: src/SDTCommonMacros.h */

#line 1 "src/SDTResonators.h"


/* Already included: src/SDTJSON.h */

#line 2 "src/SDTResonators.h"


/** @file SDTResonators.h
@defgroup resonators SDTResonators.h: Solid resonators
Physical model of a solid resonator, represented as a set of parallel
mass-spring-damper mechanical oscillators. Each oscillator corresponds to a
normal mode of resonance of the object, with the oscillation period, the mass
and the damping coefficient of each oscillator corresponding respectively to the
resonance frequency, the magnitude and the decay time of each mode. Resonant
modes can be mixed and weighted with different gains, to simulate different
pickup points on the resonating object. A single mode with a resonant frequency
of 0 Hz, infinite decay time and unity pickup gain behaves like an inertial
point mass. The model uses the impulse invariant method as discretization
scheme.
@{
*/

#ifndef SDT_RESONATORS_H
#define SDT_RESONATORS_H

#ifdef __cplusplus
extern "C" {
#endif

/** @brief Opaque data structure representing a solid resonator object. */
typedef struct SDTResonator SDTResonator;

#define SDT_RESONATOR_NMODES_DEFAULT 1
#define SDT_RESONATOR_NPICKUPS_DEFAULT 1
#define SDT_RESONATOR_NPICKUPS_MAX 16

/** @brief Object constructor.
@param[in] nModes Number of resonant modes
@param[in] nPickups Number of pickup points
@return Pointer to the new instance */
extern SDTResonator *SDTResonator_new(unsigned int nModes,
                                      unsigned int nPickups);

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTResonator_free(SDTResonator *x);

/** @brief Update inner coefficients.
Call this function whenever you change the SDT sample rate.
@param[in] x Pointer to the instance to update */
extern void SDTResonator_update(SDTResonator *x);

/** @brief Deep-copies a resonator.
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTResonator *SDTResonator_copy(SDTResonator *dest,
                                       const SDTResonator *src,
                                       unsigned char unsafe);

/** @brief Registers a resonator into the zero crossing rate
detectors list with a unique ID.
@param[in] x Resonator instance to register
@param[in] key Unique ID assigned to the resonator instance
@return Zero on success, otherwise one */
extern int SDT_registerResonator(SDTResonator *x, const char *key);

/** @brief Queries the resonators list by its unique ID.
If a resonator with the ID is present, a pointer to the zero
crossing rate detector is returned. Otherwise, a NULL pointer is returned.
@param[in] key Unique ID assigned to the resonator instance
@return Resonator instance pointer */
extern SDTResonator *SDT_getResonator(const char *key);

/** @brief Unregisters a resonator from the zero crossing rate
detectors list. If a resonator with the given ID is present,
it is unregistered from the list.
@param[in] key Unique ID of the resonator instance to
unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterResonator(const char *key);

extern json_value *_SDTResonator_toFrequencyJSON(const SDTResonator *x);
extern json_value *_SDTResonator_toDecayJSON(const SDTResonator *x);
extern json_value *_SDTResonator_toWeightJSON(const SDTResonator *x);
extern json_value *_SDTResonator_toGainJSON(const SDTResonator *x);

/** @brief Represent a resonator as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTResonator_toJSON(const SDTResonator *x);

/** @brief Set parameters of a resonator from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTResonator *SDTResonator_setParams(SDTResonator *x,
                                            const json_value *j,
                                            unsigned char unsafe);

/** @brief Initialize a resonator from a JSON object.
@param[in] x JSON object
@return Pointer to the instance */
extern SDTResonator *SDTResonator_fromJSON(const json_value *x);

/** @brief Gets the displacement of the object at a given pickup point.
@param[in] pickup Pickup point
@return Object displacement, in m */
extern double SDTResonator_getPosition(const SDTResonator *x,
                                       unsigned int pickup);

/** @brief Gets the velocity of the object at a given pickup point.
@param[in] pickup Pickup point
@return Object velocity, in m/s */
extern double SDTResonator_getVelocity(const SDTResonator *x,
                                       unsigned int pickup);

/** @brief Gets the resonant frequency for a given mode
@param[in] mode Mode number
@return Modal frequency, in Hz */
extern double SDTResonator_getFrequency(const SDTResonator *x,
                                        unsigned int mode);

/** @brief Gets the decay for a given mode
@param[in] mode Mode number
@return Modal decay, in s. A value of 0 means no decay at all (infinite decay
time) */
extern double SDTResonator_getDecay(const SDTResonator *x, unsigned int mode);

/** @brief Gets the weight for a given mode
@param[in] mode Mode number
@return Modal weight, in Kg */
extern double SDTResonator_getWeight(const SDTResonator *x, unsigned int mode);

/** @brief Gets the pickup gain for a given mode and pickup
@param[in] pickup Pickup number
@param[in] mode Mode number
@return Pickup gain */
extern double SDTResonator_getGain(const SDTResonator *x, unsigned int pickup,
                                   unsigned int mode);

/** @brief Gets the number of pickup points
@return Number of pickup points */
extern int SDTResonator_getNPickups(const SDTResonator *x);

/** @brief Gets the number of resonant modes
@return Number of resonant modes */
extern int SDTResonator_getNModes(const SDTResonator *x);

/** @brief Gets the number of active modes
@return Number of active modes */
extern int SDTResonator_getActiveModes(const SDTResonator *x);

/** @brief Gets the fragment size
@return Fragment size */
extern double SDTResonator_getFragmentSize(const SDTResonator *x);

/** @brief Sets the number of pickup points.
This function allocates memory and should not be called inside a DSP cycle.
@param[in] f Number of pickup points */
extern void SDTResonator_setNPickups(SDTResonator *x, int f);

/** @brief Sets the number of resonant modes.
This function allocates memory and should not be called inside a DSP cycle.
@param[in] f Number of resonant modes */
extern void SDTResonator_setNModes(SDTResonator *x, int f);

/** @brief Sets a modal displacement at a given pickup point
@param[in] pickup Pickup point
@param[in] f Modal displacement, in m */
extern void SDTResonator_setPosition(SDTResonator *x, unsigned int pickup,
                                     double f);

/** @brief Sets a modal velocity at a given pickup point
@param[in] pickup Pickup point
@param[in] f Modal velocity, in m/s */
extern void SDTResonator_setVelocity(SDTResonator *x, unsigned int pickup,
                                     double f);

/** @brief Sets the resonant frequency for a given mode
@param[in] mode Mode number
@param[in] f Modal frequency, in Hz */
extern void SDTResonator_setFrequency(SDTResonator *x, unsigned int mode,
                                      double f);

/** @brief Sets the decay for a given mode
@param[in] mode Mode number
@param[in] f Modal decay, in s. A value of 0 means no decay at all (infinite
decay time) */
extern void SDTResonator_setDecay(SDTResonator *x, unsigned int mode, double f);

/** @brief Sets the weight for a given mode
@param[in] mode Mode number
@param[in] f Modal weight, in Kg */
extern void SDTResonator_setWeight(SDTResonator *x, unsigned int mode,
                                   double f);

/** @brief Sets the pickup gain for a given mode and pickup
@param[in] pickup Pickup number
@param[in] mode Mode number
@param[in] f Pickup gain */
extern void SDTResonator_setGain(SDTResonator *x, unsigned int pickup,
                                 unsigned int mode, double f);

/** @brief Reduces the object into a smaller fragment.
This paramenter influences various aspects of the object: Smaller fragments
resonate louder and at higher frequencies, but with shorter decay times.
@param[in] f Fragment size, compared to the whole object [0,1] */
extern void SDTResonator_setFragmentSize(SDTResonator *x, double f);

/** @brief Sets the number of active (actually computed) modes.
@param[in] i Number of active (computed) modes */
extern void SDTResonator_setActiveModes(SDTResonator *x, unsigned int i);

/** @brief Applies a force to the resonator at a given pickup point.
The force is distributed across the modes according to their normalized pickup
gains (modal gain/sum of all gains). If the function is called multiple times in
a single DSP cycle, the applied force gets accumulated.
@param[in] pickup Pickup point
@param[in] f Applied force, in N */
extern void SDTResonator_applyForce(SDTResonator *x, unsigned int pickup,
                                    double f);

/** @brief Computes the total energy of the object, after applying all acting
forces.
@param[in] pickup Pickup point
@param[in] f External force applied at the pickup point
@return Sum of kinetic and potential energy, in J */
extern double SDTResonator_computeEnergy(SDTResonator *x, unsigned int pickup,
                                         double f);

/** @brief Signal processing routine.
Call this function at sample rate to update the internal state of the resonator.
DO NOT call this function if you plan to use any of the interactor DSP methods
instead!
See the SDTInteractors.h module documentation for further information. */
extern void SDTResonator_dsp(SDTResonator *x);

/** @} */

#ifdef __cplusplus
};
#endif

#endif

/** @} */
#line 2 "src/SDTInteractors.h"


/** @file SDTInteractors.h
@defgroup interactors SDTInteractors.h: interactions between solids
These models simulate basic mechanical interactions that can occur
between two resonators: impacts and friction.
@{ */

#ifndef SDT_INTERACTORS_H
#define SDT_INTERACTORS_H

#ifdef __cplusplus
extern "C" {
#endif

/** @defgroup interactor Interactor interface
This abstract object acts as a generic interface implemented by all interactors.
It contains two pointers to the interacting objects, information
on the chosen contact points, and an algorithm that, after reading the state
of the objects (displacement and velocity) at the specified contact points,
accordingly computes a force to be applied to those contact points. The generic
interactor should never be directly instantiated, instead it should be obtained
through the specific SDTImpact and SDTFriction constructors.
@{ */

/** @brief Opaque data structure representing the interactor interface */
typedef struct SDTInteractor SDTInteractor;

/** @brief Sets the pointer to the first interacting resonator
@param[in] p Pointer to a SDTResonator instance */
extern void SDTInteractor_setFirstResonator(SDTInteractor *x, SDTResonator *p);

/** @brief Sets the pointer to the second interacting resonator
@param[in] p Pointer to a SDTResonator instance */
extern void SDTInteractor_setSecondResonator(SDTInteractor *x, SDTResonator *p);

/** @brief Sets the contact point index for the first resonator
@param[in] Number of the first resonator pickup chosen for interaction */
extern void SDTInteractor_setFirstPoint(SDTInteractor *x, long l);

/** @brief Sets the contact point index for the second resonator
@param[in] Number of the second resonator pickup chosen for interaction */
extern void SDTInteractor_setSecondPoint(SDTInteractor *x, long l);

/** @brief Gets the pointer to the first interacting resonator
@param[in] p The pointer to the first interacting resonator */
extern SDTResonator *SDTInteractor_getFirstResonator(const SDTInteractor *x);

/** @brief Gets the pointer to the second interacting resonator
@param[in] p The pointer to the second interacting resonator */
extern SDTResonator *SDTInteractor_getSecondResonator(const SDTInteractor *x);

/** @brief Gets the contact point index for the first resonator
@return Number of the first resonator pickup chosen for interaction */
extern long SDTInteractor_getFirstPoint(const SDTInteractor *x);

/** @brief Gets the contact point index for the second resonator
@return Number of the second resonator pickup chosen for interaction */
extern long SDTInteractor_getSecondPoint(const SDTInteractor *x);

/** @brief Computes a force to apply to the contact points,
based on the resonators' state at the chosen pickups */
extern double SDTInteractor_computeForce(SDTInteractor *x);

/** @brief Signal processing routine.
Convenience method to compute the interaction force, apply it to the resonators
and update their state. This method already calls the DSP routines of the two
resonators, so be sure not to call them if you use this method.
@param[in] f0 Applied force to the first resonator
@param[in] v0 Applied velocity to the first resonator (resets position to 0, or
to make contact with second object if present)
@param[in] s0 Fragment size of the first resonator
@param[in] f1 Applied force to the second resonator
@param[in] v1 Applied velocity to the second resonator (resets position to 0, or
to make contact with first object if present)
@param[in] s1 Fragment size of the second resonator
@param[out] outs Displacement of the resonators at their pickup points */
extern void SDTInteractor_dsp(SDTInteractor *x, double f0, double v0, double s0,
                              double f1, double v1, double s1, double *outs);

/** @brief Update interactors in the interactors list that involve
the specified resonator.

Call this function after un/registering a #SDTResonator or a #SDTInteractor
@param[in] key Unique ID of a resonator */
extern void SDT_updateInteractors(const char *key);

/** @brief Deep-copies an interactor
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTInteractor *SDTInteractor_copy(SDTInteractor *dest,
                                         const SDTInteractor *src,
                                         unsigned char unsafe);

/** @brief Registers an interactor into the interactors list with two unique
IDs, one for each resonator. If resonators with the same IDs are present, they
are immediately bound to the interactor.
@param[in] x Resonator instance to register
@param[in] key0 Unique ID of the first resonator
@param[in] key1 Unique ID of the second resonator */
extern int SDT_registerInteractor(SDTInteractor *x, const char *key0,
                                  const char *key1);

/** @brief Retrieves an interactor from the interactors list.
If an interactor with the given IDs is present, it is retrieved from the list.
@param[in] key0 Unique ID of the first resonator
@param[in] key1 Unique ID of the second resonator
@return Interactor instance pointer */
extern SDTInteractor *SDT_getInteractor(const char *key0, const char *key1);

/** @brief Unregisters an interactor from the interactors list.
If an interactor with the given IDs is present, it is unregistered from the
list.
@param[in] key0 Unique ID of the first resonator
@param[in] key1 Unique ID of the second resonator */
extern int SDT_unregisterInteractor(const char *key0, const char *key1);

/** @brief Represent an interactor as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTInteractor_toJSON(const SDTInteractor *x);

/** @brief Initialize an interactor from a JSON object.
@param[in] x JSON object
@return Pointer to the instance */
extern SDTInteractor *SDTInteractor_fromJSON(const json_value *x);

/** @brief Set parameters of an interactor from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTInteractor *SDTInteractor_setParams(SDTInteractor *x,
                                              const json_value *j,
                                              unsigned char unsafe);

/** @} */

/** @defgroup impact Impact
Simulates a non-linear impact, computing impact force from the total
compression, namely the relative displacement between the two contact points.
The algorithm is based on the Hunt-Crossley impact model, with the resulting
force being the sum of an elastic component and a dissipative term.

The elastic component is parameterized by the force stiffness (or elasticity)
and a non-linear exponent which models the local geometry around the contact
area. The linear dissipative component is parameterized by a dissipation
(damping) weight.
@{ */

/** @brief Opaque data structure representing the internal state of an impact
 * interactor. */
typedef struct SDTImpact SDTImpact;

/** @brief Object constructor.
@return Pointer to a SDTInteractor instance, configured for the impact case */
extern SDTInteractor *SDTImpact_new();

/** @brief Check if the interactor is an Impact
@return Truth value of the check */
extern int SDTInteractor_isImpact(const SDTInteractor *x);

/** @brief Object destructor.
param[in] Pointer to a SDTInteractor instance, configured for the impact case.
*/
extern void SDTImpact_free(SDTInteractor *x);

/** @brief Gets the impact stiffness.
@return Impact stiffness */
extern double SDTImpact_getStiffness(const SDTInteractor *x);

/** @brief Gets the dissipation coefficient.
@return Dissipation coefficient */
extern double SDTImpact_getDissipation(const SDTInteractor *x);

/** @brief Gets the shape factor.
@return Shape factor */
extern double SDTImpact_getShape(const SDTInteractor *x);

/** @brief Sets the impact stiffness.
@param[in] f Impact stiffness (>> 1) */
extern void SDTImpact_setStiffness(SDTInteractor *x, double f);

/** @brief Sets the dissipation coefficient.
@param[in] f Dissipation coefficient, positive scalar */
extern void SDTImpact_setDissipation(SDTInteractor *x, double f);

/** @brief Sets the shape factor.
@param[in] f Shape factor. Must be > 1, with 1.5 = spherical shape. Optimal
range [1,4] */
extern void SDTImpact_setShape(SDTInteractor *x, double f);

/** @} */

/** @} */

/** @defgroup friction Friction
Elasto-plastic friction model, computing friction force from the relative
velocity between the two contact points. The resulting force is the sum of four
components: an elastic term, an internal dissipation term, a viscosity term, and
finally a random term representing noise related to the surface roughness.

More subtle phenomena, such as pre-sliding behavior
(gradual increase of the friction force for very small displacements),
are simulated by the "plastic" part of the algorithm and parametrized
by several other values, such as static/dynamic friction coefficients,
break-away and Stribeck velocity, and so on.

These phenomena are mostly related to the transients and are worth being modeled
despite the added complexity of the algorithm because of their importance
for a realistic simulation of friction sounds.
@{ */

/** @brief Opaque data structure representing the internal state of a friction
 * interactor. */
typedef struct SDTFriction SDTFriction;

/** @brief Object constructor.
@return Pointer to a SDTInteractor instance, configured for the friction case */
extern SDTInteractor *SDTFriction_new();

/** @brief Check if the interactor is a Friction
@return Truth value of the check */
extern int SDTInteractor_isFriction(const SDTInteractor *x);

/** @brief Object destructor.
param[in] Pointer to a SDTInteractor instance, configured for the friction case.
*/
extern void SDTFriction_free(SDTInteractor *x);

/** @brief Sets the perpendicular force (pressure) applied to the two sliding
resonators.
@param[in] f Normal force, in N */
extern void SDTFriction_setNormalForce(SDTInteractor *x, double f);

/** @brief Sets the Stribeck velocity.
@param[in] f Stribeck velocity, in m/s */
extern void SDTFriction_setStribeckVelocity(SDTInteractor *x, double f);

/** @brief Sets the static friction coefficient.
@param[in] f Static friction coefficient [0,1] */
extern void SDTFriction_setStaticCoefficient(SDTInteractor *x, double f);

/** @brief Sets the dynamic friction coefficient.
@param[in] f Dynamic friction coefficient [0,1]. Should be less than the static
friction coefficient */
extern void SDTFriction_setDynamicCoefficient(SDTInteractor *x, double f);

/** @brief Sets the break away coefficient.
@param[in] f Break away coefficient, positive scalar */
extern void SDTFriction_setBreakAway(SDTInteractor *x, double f);

/** @brief Sets the contact stiffness.
@param[in] f Contact stiffness, positive scalar */
extern void SDTFriction_setStiffness(SDTInteractor *x, double f);

/** @brief Sets the dissipation coefficient.
@param[in] f Dissipation coefficient, positive scalar */
extern void SDTFriction_setDissipation(SDTInteractor *x, double f);

/** @brief Sets the contact viscosity.
@param[in] f Contact viscosity, positive scalar */
extern void SDTFriction_setViscosity(SDTInteractor *x, double f);

/** @brief Sets the surface roughness.
@param[in] f Surface roughness, positive scalar */
extern void SDTFriction_setNoisiness(SDTInteractor *x, double f);

/** @brief Gets the perpendicular force (pressure) applied to the two sliding
resonators.
@return Normal force, in N */
extern double SDTFriction_getNormalForce(const SDTInteractor *x);

/** @brief Gets the Stribeck velocity.
@return Stribeck velocity, in m/s */
extern double SDTFriction_getStribeckVelocity(const SDTInteractor *x);

/** @brief Gets the static friction coefficient.
@return Static friction coefficient [0,1] */
extern double SDTFriction_getStaticCoefficient(const SDTInteractor *x);

/** @brief Gets the dynamic friction coefficient.
@return Dynamic friction coefficient [0,1] */
extern double SDTFriction_getDynamicCoefficient(const SDTInteractor *x);

/** @brief Gets the break away coefficient.
@return Break away coefficient */
extern double SDTFriction_getBreakAway(const SDTInteractor *x);

/** @brief Gets the contact stiffness.
@return Contact stiffness */
extern double SDTFriction_getStiffness(const SDTInteractor *x);

/** @brief Gets the dissipation coefficient.
@return Dissipation coefficient */
extern double SDTFriction_getDissipation(const SDTInteractor *x);

/** @brief Gets the contact viscosity.
@return Contact viscosity */
extern double SDTFriction_getViscosity(const SDTInteractor *x);

/** @brief Gets the surface roughness.
@return Surface roughness */
extern double SDTFriction_getNoisiness(const SDTInteractor *x);

/** @} */

#ifdef __cplusplus
};
#endif

#endif

/** @} */

#line 1 "src/SDTInteractors.c"


#include <math.h>
#include <stdlib.h>

/* Already included: src/SDTCommon.h */

#line 6 "src/SDTInteractors.c"


/* Already included: src/SDTOscillators.h */

#line 7 "src/SDTInteractors.c"


/* Already included: src/SDTStructs.h */

#line 8 "src/SDTInteractors.c"



#define MAX_ERROR 0.001
#define MAX_ITERATIONS 50

#define SDT_INTERACTOR Interactor
#define SDT_INTERACTOR_ATTRIBUTES(T, A)                 \
  A(T, contact0, int, FirstPoint, contact0, integer, 0) \
  A(T, contact1, int, SecondPoint, contact1, integer, 0)

#define SDT_IMPACT Impact
#define SDT_IMPACT_ATTRIBUTES(T, A)                        \
  A(T, shape, double, Shape, shape, double, 0)             \
  A(T, stiffness, double, Stiffness, stiffness, double, 0) \
  A(T, dissipation, double, Dissipation, dissipation, double, 0)

#define SDT_FRICTION Friction
#define SDT_FRICTION_ATTRIBUTES(T, A)                     \
  A(T, , double, NormalForce, force, double, 0)           \
  A(T, , double, StribeckVelocity, stribeck, double, 0)   \
  A(T, , double, StaticCoefficient, kStatic, double, 0)   \
  A(T, , double, DynamicCoefficient, kDynamic, double, 0) \
  A(T, , double, BreakAway, breakAway, double, 0)         \
  A(T, , double, Stiffness, stiffness, double, 0)         \
  A(T, , double, Dissipation, dissipation, double, 0)     \
  A(T, , double, Viscosity, viscosity, double, 0)         \
  A(T, , double, Noisiness, noisiness, double, 0)

struct SDTInteractor {
  SDTResonator *obj0, *obj1;
  long contact0, contact1;
  double energy;
  void *state;
  double (*computeForce)(SDTInteractor *x);
};

SDTInteractor *SDTInteractor_new() {
  SDTInteractor *x;

  x = (SDTInteractor *)malloc(sizeof(SDTInteractor));
  x->obj0 = NULL;
  x->obj1 = NULL;
  x->contact0 = 0;
  x->contact1 = 0;
  x->energy = 0.0;
  x->state = NULL;
  x->computeForce = NULL;
  return x;
}

void SDTInteractor_free(SDTInteractor *x) {
  if (x->state) {
    free(x->state);
    x->state = NULL;
  }
  free(x);
}

void SDTInteractor_setFirstResonator(SDTInteractor *x, SDTResonator *p) {
  x->obj0 = p;
}

void SDTInteractor_setSecondResonator(SDTInteractor *x, SDTResonator *p) {
  x->obj1 = p;
}

void SDTInteractor_setFirstPoint(SDTInteractor *x, long l) { x->contact0 = l; }

void SDTInteractor_setSecondPoint(SDTInteractor *x, long l) { x->contact1 = l; }

SDTResonator *SDTInteractor_getFirstResonator(const SDTInteractor *x) {
  return x->obj0;
}

SDTResonator *SDTInteractor_getSecondResonator(const SDTInteractor *x) {
  return x->obj1;
}

long SDTInteractor_getFirstPoint(const SDTInteractor *x) { return x->contact0; }

long SDTInteractor_getSecondPoint(const SDTInteractor *x) {
  return x->contact1;
}

double SDTInteractor_computeForce(SDTInteractor *x) {
  double f, h, w, f0, f1;
  int count;

  f = x->computeForce(x);
  h = SDTResonator_computeEnergy(x->obj0, x->contact0, 0.0) +
      SDTResonator_computeEnergy(x->obj1, x->contact1, 0.0) + x->energy;
  w = SDTResonator_computeEnergy(x->obj0, x->contact0, f) +
      SDTResonator_computeEnergy(x->obj1, x->contact1, -f) - h;
  count = 0.0;
  if (w > 0.0) {
    f0 = 0.0;
    f1 = f;
    while ((w > 0.0 || w < -MAX_ERROR * h) && count < MAX_ITERATIONS) {
      f = (f0 + f1) / 2.0;
      w = SDTResonator_computeEnergy(x->obj0, x->contact0, f) +
          SDTResonator_computeEnergy(x->obj1, x->contact1, -f) - h;
      if (w < 0)
        f0 = f;
      else
        f1 = f;
      count++;
    }
  }
  x->energy = -w;
  return f;
}

void SDTInteractor_dsp(SDTInteractor *x, double f0, double v0, double s0,
                       double f1, double v1, double s1, double *outs) {
  double f, p;
  long pickup, nPickups0, nPickups1;

  // Apply external changes to first object
  if (x->obj0) SDTResonator_applyForce(x->obj0, x->contact0, f0);
  if (x->obj1) SDTResonator_applyForce(x->obj1, x->contact1, f1);
  if (s0 && x->obj0) SDTResonator_setFragmentSize(x->obj0, s0);
  if (s1 && x->obj1) SDTResonator_setFragmentSize(x->obj1, s1);
  if (v0 && x->obj0) {
    p = x->obj1 ? SDTResonator_getPosition(x->obj1, x->contact1) : 0.0;
    SDTResonator_setPosition(x->obj0, x->contact0, p);
    SDTResonator_setVelocity(x->obj0, x->contact0, v0);
  }
  if (v1 && x->obj1) {
    p = x->obj0 ? SDTResonator_getPosition(x->obj0, x->contact0) : 0.0;
    SDTResonator_setPosition(x->obj1, x->contact1, p);
    SDTResonator_setVelocity(x->obj1, x->contact1, v1);
  }
  // Compute internal forces
  if (x->obj0 && x->obj1) {
    f = SDTInteractor_computeForce(x);
    SDTResonator_applyForce(x->obj0, x->contact0, f);
    SDTResonator_applyForce(x->obj1, x->contact1, -f);
  }
  // Update state of first object
  nPickups0 = 0;
  if (x->obj0) {
    SDTResonator_dsp(x->obj0);
    nPickups0 = SDTResonator_getNPickups(x->obj0);
    for (pickup = 0; pickup < nPickups0; pickup++) {
      outs[pickup] = SDTResonator_getPosition(x->obj0, pickup);
    }
  }
  // Update state of second object
  nPickups1 = 0;
  if (x->obj1) {
    SDTResonator_dsp(x->obj1);
    nPickups1 = SDTResonator_getNPickups(x->obj1);
    for (pickup = 0; pickup < nPickups1; pickup++) {
      outs[nPickups0 + pickup] = SDTResonator_getPosition(x->obj1, pickup);
    }
  }
}

SDTInteractor *SDTInteractor_copy(SDTInteractor *dest, const SDTInteractor *src,
                                  unsigned char unsafe) {
  if (dest->computeForce && dest->computeForce == src->computeForce) {
    SDTInteractor_setFirstResonator(dest, SDTInteractor_getFirstResonator(src));
    SDTInteractor_setSecondResonator(dest,
                                     SDTInteractor_getSecondResonator(src));
    json_value *j = SDTInteractor_toJSON(src);
    SDTInteractor_setParams(dest, j, unsafe);
    json_builder_free(j);
  } else {
    SDT_LOG(ERROR,
            "Copy won't be performed because source and destination of "
            "SDTInteractor_copy() are interactors of different types.\n");
  }
  return dest;
}

/** @brief Set impact state from a JSON object.
@param[in] x Pointer to the interactor
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
static SDTInteractor *_SDTImpact_setStateParams(SDTInteractor *x,
                                                const json_value *j,
                                                unsigned char unsafe);

/** @brief Set friction state from a JSON object.
@param[in] x Pointer to the interactor
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
static SDTInteractor *_SDTFriction_setStateParams(SDTInteractor *x,
                                                  const json_value *j,
                                                  unsigned char unsafe);

/** @brief Implement resonator setting from JSON for interactors
@param[in] VAR Structure variable identifier
@param[in] JVAR JSON variable identifier
@param[in] CATTR C attribute name
@param[in] KEY JSON attribute key */
#define _SDT_INTERACTOR_SET_RESONATOR_FROM_KEY(VAR, JVAR, CATTR, KEY) \
  {                                                                   \
    const json_value *v_##KEY;                                        \
    SDTResonator *r_##KEY;                                            \
    if ((v_##KEY = SDTJSON_object_get_by_key(JVAR, #KEY)) &&          \
        (v_##KEY->type == json_string) &&                             \
        (r_##KEY = SDT_getResonator(v_##KEY->u.string.ptr))) {        \
      SDTInteractor_set##CATTR(VAR, r_##KEY);                         \
    }                                                                 \
  }

SDTInteractor *SDTInteractor_setParams(SDTInteractor *x, const json_value *j,
                                       unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_PARAM_FROM_JSON(Interactor, x, j, FirstPoint, contact0, integer);
  _SDT_SET_PARAM_FROM_JSON(Interactor, x, j, SecondPoint, contact1, integer);

  _SDT_INTERACTOR_SET_RESONATOR_FROM_KEY(x, j, FirstResonator, key0);
  _SDT_INTERACTOR_SET_RESONATOR_FROM_KEY(x, j, SecondResonator, key1);

  if (SDTInteractor_isImpact(x)) _SDTImpact_setStateParams(x, j, unsafe);
  if (SDTInteractor_isFriction(x)) _SDTFriction_setStateParams(x, j, unsafe);

  return x;
}

/** @brief Add impact state to a JSON object.
@param[in] x Pointer to the interactor
@param[in] JSON object */
static json_value *_SDTImpact_addStateToJSON(const SDTInteractor *x,
                                             json_value *j);

/** @brief Add friction state to a JSON object.
@param[in] x Pointer to the interactor
@param[in] JSON object */
static json_value *_SDTFriction_addStateToJSON(const SDTInteractor *x,
                                               json_value *j);

json_value *SDTInteractor_toJSON(const SDTInteractor *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "contact0",
                   json_integer_new(SDTInteractor_getFirstPoint(x)));
  json_object_push(obj, "contact1",
                   json_integer_new(SDTInteractor_getSecondPoint(x)));

  if (SDTInteractor_isImpact(x)) _SDTImpact_addStateToJSON(x, obj);
  if (SDTInteractor_isFriction(x)) _SDTFriction_addStateToJSON(x, obj);

  return obj;
}

static SDTHashmap *hashmap_interactors0 = NULL;
static SDTHashmap *hashmap_interactors1 = NULL;

int SDT_registerInteractor(SDTInteractor *x, const char *key0,
                           const char *key1) {
  if (!hashmap_interactors0)
    hashmap_interactors0 = SDTHashmap_new(SDT_HASHMAP_SIZE_DEFAULT);
  if (!hashmap_interactors1)
    hashmap_interactors1 = SDTHashmap_new(SDT_HASHMAP_SIZE_DEFAULT);
  if (SDTHashmap_get(hashmap_interactors0, key0)) {
    SDT_LOGA(WARN, "Not registering. First key already present: %s\n", key0);
    return 1;
  }
  if (SDTHashmap_get(hashmap_interactors1, key1)) {
    SDT_LOGA(WARN, "Not registering. Second key already present: %s\n", key1);
    return 1;
  }

  SDTHashmap_put(hashmap_interactors0, key0, x);
  SDTHashmap_put(hashmap_interactors1, key1, x);
  SDT_updateInteractors(key0);
  SDT_updateInteractors(key1);
  return 0;
}

SDTInteractor *SDT_getInteractor(const char *key0, const char *key1) {
  if (!hashmap_interactors0 || !hashmap_interactors1) return 0;
  SDTInteractor *x0 = SDTHashmap_get(hashmap_interactors0, key0);
  return (x0 && x0 == SDTHashmap_get(hashmap_interactors1, key1)) ? x0 : 0;
}

#define _SDT_POP_INTERACTOR_HASHMAP(I)                      \
  SDTHashmap_del(hashmap_interactors##I, key##I);           \
  if (SDTHashmap_empty(hashmap_interactors##I)) {           \
    SDT_LOGA(DEBUG, "Deleting hashmap (was emptied): %p\n", \
             hashmap_interactors##I);                       \
    SDTHashmap_free(hashmap_interactors##I);                \
    hashmap_interactors##I = NULL;                          \
  }                                                         \
  SDT_updateInteractors(key##I);

int SDT_unregisterInteractor(const char *key0, const char *key1) {
  if (!SDT_getInteractor(key0, key1)) return 1;
  _SDT_POP_INTERACTOR_HASHMAP(0)
  _SDT_POP_INTERACTOR_HASHMAP(1)
  return 0;
}

#define _SDT_ORDINAL_0 First
#define _SDT_ORDINAL_1 Second
#define _SDT_ORDINAL(I) _SDT_ORDINAL_##I
#define _SDT_UPDATE_INTERACTORS(I)                                           \
  if (hashmap_interactors##I) {                                              \
    SDTResonator *resonator = SDT_getResonator(key);                         \
    SDTInteractor *interactor = SDTHashmap_get(hashmap_interactors##I, key); \
    if (interactor) {                                                        \
      CONCAT(CONCAT(SDTInteractor_set, _SDT_ORDINAL(I)), Resonator)          \
      (interactor, resonator);                                               \
    }                                                                        \
  }

void SDT_updateInteractors(const char *key) {
  _SDT_UPDATE_INTERACTORS(0)
  _SDT_UPDATE_INTERACTORS(1)
}

//-------------------------------------------------------------------------------------//

struct SDTImpact {
  double stiffness, dissipation, shape;
};

double SDTImpact_MarhefkaOrin(SDTInteractor *x) {
  SDTImpact *s = x->state;
  double p, v, f;

  p = SDTResonator_getPosition(x->obj1, x->contact1) -
      SDTResonator_getPosition(x->obj0, x->contact0);
  if (p <= 0.0) {
    x->energy = 0.0;
    return 0.0;
  }
  v = SDTResonator_getVelocity(x->obj1, x->contact1) -
      SDTResonator_getVelocity(x->obj0, x->contact0);
  f = s->stiffness * pow(p, s->shape) * (1.0 + s->dissipation * v);
  return f;
}

SDTInteractor *SDTImpact_new() {
  SDTInteractor *x;
  SDTImpact *s;

  x = SDTInteractor_new();
  s = (SDTImpact *)malloc(sizeof(SDTImpact));
  s->stiffness = 0.0;
  s->dissipation = 0.0;
  s->shape = 0.0;
  x->state = s;
  x->computeForce = SDTImpact_MarhefkaOrin;
  return x;
}

SDTInteractor *SDTImpact_copy(SDTInteractor *dest, const SDTInteractor *src,
                              unsigned char unsafe) {
  return SDTInteractor_copy(dest, src, unsafe);
}

int SDTInteractor_isImpact(const SDTInteractor *x) {
  return x->computeForce == SDTImpact_MarhefkaOrin;
}

void SDTImpact_free(SDTInteractor *x) { SDTInteractor_free(x); }

double SDTImpact_getStiffness(const SDTInteractor *x) {
  return ((SDTImpact *)x->state)->stiffness;
}

double SDTImpact_getDissipation(const SDTInteractor *x) {
  return ((SDTImpact *)x->state)->dissipation;
}

double SDTImpact_getShape(const SDTInteractor *x) {
  return ((SDTImpact *)x->state)->shape;
}

void SDTImpact_setStiffness(SDTInteractor *x, double f) {
  ((SDTImpact *)x->state)->stiffness = fmax(0.0, f);
}

void SDTImpact_setDissipation(SDTInteractor *x, double f) {
  ((SDTImpact *)x->state)->dissipation = fmax(0.0, f);
}

void SDTImpact_setShape(SDTInteractor *x, double f) {
  ((SDTImpact *)x->state)->shape = fmax(1.0, f);
}

static json_value *_SDTImpact_addStateToJSON(const SDTInteractor *x,
                                             json_value *j) {
  json_object_push(j, "stiffness", json_double_new(SDTImpact_getStiffness(x)));
  json_object_push(j, "dissipation",
                   json_double_new(SDTImpact_getDissipation(x)));
  json_object_push(j, "shape", json_double_new(SDTImpact_getShape(x)));
  return j;
}

static SDTInteractor *_SDTImpact_setStateParams(SDTInteractor *x,
                                                const json_value *j,
                                                unsigned char unsafe) {
  _SDT_SET_DOUBLE_FROM_JSON(Impact, x, j, Stiffness, stiffness);
  _SDT_SET_DOUBLE_FROM_JSON(Impact, x, j, Dissipation, dissipation);
  _SDT_SET_DOUBLE_FROM_JSON(Impact, x, j, Shape, shape);
  return x;
}

//-------------------------------------------------------------------------------------//

struct SDTFriction {
  double fn, vs, ks, kd, kba, s0, s1, s2, s3, fs, fc, z;
};

double SDTFriction_ElastoPlastic(SDTInteractor *x) {
  SDTFriction *s = (SDTFriction *)x->state;
  double v, vRatio, vSgn, zSgn, zss, zba, alpha, dz, w, f;

  x->energy = 0.0;
  v = SDTResonator_getVelocity(x->obj1, x->contact1) -
      SDTResonator_getVelocity(x->obj0, x->contact0);
  if (s->fn <= 0.0) {
    s->z = 0.0;
    return 0.0;
  }
  vRatio = v / s->vs;
  vSgn = SDT_signum(v);
  zSgn = SDT_signum(s->z);
  zss = vSgn * (s->fc + (s->fs - s->fc) * exp(-vRatio * vRatio)) / s->s0;
  zba = vSgn * s->kba * s->fc / s->s0;
  if (vSgn != zSgn)
    alpha = 0.0;
  else if (fabs(s->z) < fabs(zba))
    alpha = 0.0;
  else if (fabs(s->z) < fabs(zss))
    alpha = 0.5 + 0.5 * sin(SDT_PI * (s->z - 0.5 * (zss + zba)) / (zss - zba));
  else
    alpha = 1.0;
  dz = v * (1.0 - alpha * s->z / zss);
  if (!isnormal(dz)) dz = 0.0;
  w = SDT_whiteNoise() * sqrt(fabs(v) * s->fn);
  f = s->s0 * s->z + s->s1 * dz + s->s2 * v + s->s3 * w;
  s->z += dz * SDT_timeStep;
  return f;
}

SDTInteractor *SDTFriction_new() {
  SDTInteractor *x;
  SDTFriction *s;

  x = SDTInteractor_new();
  s = (SDTFriction *)malloc(sizeof(SDTFriction));
  s->fn = 0.0;
  s->vs = 0.1;
  s->ks = 0.8;
  s->kd = 0.2;
  s->kba = 0.1;
  s->s0 = 1000.0;
  s->s1 = 10.0;
  s->s2 = 10.0;
  s->s3 = 0.5;
  s->fs = 0.0;
  s->fc = 0.0;
  s->z = 0.0;
  x->state = s;
  x->computeForce = SDTFriction_ElastoPlastic;
  return x;
}

SDTInteractor *SDTFriction_copy(SDTInteractor *dest, const SDTInteractor *src,
                                unsigned char unsafe) {
  return SDTInteractor_copy(dest, src, unsafe);
}

int SDTInteractor_isFriction(const SDTInteractor *x) {
  return x->computeForce == SDTFriction_ElastoPlastic;
}

void SDTFriction_free(SDTInteractor *x) { SDTInteractor_free(x); }

void SDTFriction_setNormalForce(SDTInteractor *x, double f) {
  SDTFriction *s = (SDTFriction *)x->state;
  s->fn = fmax(0.0, f);
  s->fs = s->fn * s->ks;
  s->fc = s->fn * s->kd;
}

void SDTFriction_setStribeckVelocity(SDTInteractor *x, double f) {
  ((SDTFriction *)x->state)->vs = fmax(0.0, f);
}

void SDTFriction_setStaticCoefficient(SDTInteractor *x, double f) {
  SDTFriction *s = (SDTFriction *)x->state;
  s->ks = SDT_fclip(f, 0.0, 1.0);
  s->fs = s->fn * s->ks;
}

void SDTFriction_setDynamicCoefficient(SDTInteractor *x, double f) {
  SDTFriction *s = (SDTFriction *)x->state;
  s->kd = SDT_fclip(f, 0.0, 1.0);
  s->fc = s->fn * s->kd;
}

void SDTFriction_setBreakAway(SDTInteractor *x, double f) {
  ((SDTFriction *)x->state)->kba = SDT_fclip(f, 0.0, 1.0);
}

void SDTFriction_setStiffness(SDTInteractor *x, double f) {
  ((SDTFriction *)x->state)->s0 = fmax(0.0, f);
}

void SDTFriction_setDissipation(SDTInteractor *x, double f) {
  ((SDTFriction *)x->state)->s1 = fmax(0.0, f);
}

void SDTFriction_setViscosity(SDTInteractor *x, double f) {
  ((SDTFriction *)x->state)->s2 = fmax(0.0, f);
}

void SDTFriction_setNoisiness(SDTInteractor *x, double f) {
  ((SDTFriction *)x->state)->s3 = fmax(0.0, f);
}

double SDTFriction_getNormalForce(const SDTInteractor *x) {
  return ((SDTFriction *)x->state)->fn;
}

double SDTFriction_getStribeckVelocity(const SDTInteractor *x) {
  return ((SDTFriction *)x->state)->vs;
}

double SDTFriction_getStaticCoefficient(const SDTInteractor *x) {
  return ((SDTFriction *)x->state)->ks;
}

double SDTFriction_getDynamicCoefficient(const SDTInteractor *x) {
  return ((SDTFriction *)x->state)->kd;
}

double SDTFriction_getBreakAway(const SDTInteractor *x) {
  return ((SDTFriction *)x->state)->kba;
}

double SDTFriction_getStiffness(const SDTInteractor *x) {
  return ((SDTFriction *)x->state)->s0;
}

double SDTFriction_getDissipation(const SDTInteractor *x) {
  return ((SDTFriction *)x->state)->s1;
}

double SDTFriction_getViscosity(const SDTInteractor *x) {
  return ((SDTFriction *)x->state)->s2;
}

double SDTFriction_getNoisiness(const SDTInteractor *x) {
  return ((SDTFriction *)x->state)->s3;
}

static json_value *_SDTFriction_addStateToJSON(const SDTInteractor *x,
                                               json_value *j) {
  json_object_push(j, "force", json_double_new(SDTFriction_getNormalForce(x)));
  json_object_push(j, "stribeck",
                   json_double_new(SDTFriction_getStribeckVelocity(x)));
  json_object_push(j, "kStatic",
                   json_double_new(SDTFriction_getStaticCoefficient(x)));
  json_object_push(j, "kDynamic",
                   json_double_new(SDTFriction_getDynamicCoefficient(x)));
  json_object_push(j, "breakAway",
                   json_double_new(SDTFriction_getBreakAway(x)));
  json_object_push(j, "stiffness",
                   json_double_new(SDTFriction_getStiffness(x)));
  json_object_push(j, "dissipation",
                   json_double_new(SDTFriction_getDissipation(x)));
  json_object_push(j, "viscosity",
                   json_double_new(SDTFriction_getViscosity(x)));
  json_object_push(j, "noisiness",
                   json_double_new(SDTFriction_getNoisiness(x)));
  return j;
}

static SDTInteractor *_SDTFriction_setStateParams(SDTInteractor *x,
                                                  const json_value *j,
                                                  unsigned char unsafe) {
  _SDT_SET_DOUBLE_FROM_JSON(Friction, x, j, NormalForce, force);
  _SDT_SET_DOUBLE_FROM_JSON(Friction, x, j, StribeckVelocity, stribeck);
  _SDT_SET_DOUBLE_FROM_JSON(Friction, x, j, StaticCoefficient, kStatic);
  _SDT_SET_DOUBLE_FROM_JSON(Friction, x, j, DynamicCoefficient, kDynamic);
  _SDT_SET_DOUBLE_FROM_JSON(Friction, x, j, BreakAway, breakAway);
  _SDT_SET_DOUBLE_FROM_JSON(Friction, x, j, Stiffness, stiffness);
  _SDT_SET_DOUBLE_FROM_JSON(Friction, x, j, Dissipation, dissipation);
  _SDT_SET_DOUBLE_FROM_JSON(Friction, x, j, Viscosity, viscosity);
  _SDT_SET_DOUBLE_FROM_JSON(Friction, x, j, Noisiness, noisiness);
  return x;
}

/* Upstream source: src/SDTJSON.c */
#line 1 "src/SDTJSON.c"

/* Already included: src/SDTJSON.h */

#line 1 "src/SDTJSON.c"


#include <libgen.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

/* Already included: src/SDTCommon.h */

#line 10 "src/SDTJSON.c"


json_value *SDTJSON_reads(const char *s, int n) {
  if (n < 0) n = strlen(s);
  json_settings settings = {};
  settings.value_extra =
      json_builder_extra;  // Makes it compatible with json-builder
  char err[json_error_max];
  json_value *v = json_parse_ex(&settings, (json_char *)s, n, err);
  return v;
}

json_value *SDTJSON_read(const char *fpath) {
  json_value *v = 0;
  int N = 0;
  FILE *fp;

  fp = fopen(fpath, "r");
  if (fp) {
    // Get size
    fseek(fp, 0, SEEK_END);
    N = ftell(fp);
    rewind(fp);

    char *s = (char *)malloc(sizeof(char) * (N + 1));
    s[N] = 0;
    N = fread(s, 1, N, fp);
    fclose(fp);

    // Delimit JSON string
    long int i_start = 0, i_stop = N;
    for (long int i = 0; i < N; ++i)
      if (s[i] == '{') {
        i_start = i;
        break;
      }
    for (long int i = N - 1; i > 0; --i)
      if (s[i] == '}') {
        i_stop = i + 1;
        break;
      }

    v = SDTJSON_reads(s + i_start, i_stop - i_start);
    free(s);
  }
  return v;
}

static char *_SDTJSON_dumps_inner(const json_value *x,
                                  const json_serialize_opts *SDTJSON_opts) {
  size_t n_chars = json_measure_ex(x, *SDTJSON_opts);
  char *s = malloc(sizeof(char) * n_chars);
  if (s) json_serialize_ex(s, x, *SDTJSON_opts);
  return s;
}

char *SDTJSON_dumps(const json_value *x) {
  static const json_serialize_opts SDTJSON_opts = {
      json_serialize_mode_multiline, 0, 2};
  return _SDTJSON_dumps_inner(x, &SDTJSON_opts);
}

char *SDTJSON_dumps_packed(const json_value *x) {
  static const json_serialize_opts SDTJSON_opts = {json_serialize_mode_packed,
                                                   0, 0};
  return _SDTJSON_dumps_inner(x, &SDTJSON_opts);
}

int SDTJSON_dump(const json_value *x, const char *fpath) {
  int return_code = 0;
  char *s = SDTJSON_dumps(x);
  if (s) {
    FILE *f = fopen(fpath, "w");
    if (f) {
      fprintf(f, "%s", s);
      fclose(f);
    } else
      return_code = 1;
    free(s);
  } else
    return_code = 2;

  return return_code;
}

const json_value *SDTJSON_object_get_by_key(const json_value *x,
                                            const char *key) {
  if (!x || (x->type != json_object)) return 0;
  for (unsigned int i = 0; i < x->u.object.length; ++i)
    if (!strcmp(key, x->u.object.values[i].name))
      return x->u.object.values[i].value;
  return 0;
}

double SDTJSON_array_get_number(const json_value *x, unsigned int idx,
                                double dflt) {
  if (x && (x->type == json_array) && (idx < x->u.array.length)) {
    if (x->u.array.values[idx]->type == json_integer)
      return (double)x->u.array.values[idx]->u.integer;
    else if (x->u.array.values[idx]->type == json_double)
      return x->u.array.values[idx]->u.dbl;
  }
  return dflt;
}

json_value *SDTJSON_deepcopy(const json_value *value) {
  if (!value) return 0;
  json_value *sub;
  switch (value->type) {
    case json_null:
      return json_null_new();
    case json_boolean:
      return json_boolean_new(value->u.boolean);
    case json_string:
      return json_string_new(value->u.string.ptr);
    case json_double:
      return json_double_new(value->u.dbl);
    case json_integer:
      return json_integer_new(value->u.integer);
    case json_array:
      sub = json_array_new(0);
      for (unsigned int i = 0; i < value->u.array.length; ++i)
        json_array_push(sub, SDTJSON_deepcopy(value->u.array.values[i]));
      return sub;
    case json_object:
      sub = json_object_new(0);
      for (unsigned int i = 0; i < value->u.object.length; ++i)
        json_object_push(sub, value->u.object.values[i].name,
                         SDTJSON_deepcopy(value->u.object.values[i].value));
      return sub;
    default:
      return 0;
  }
}

/* Upstream source: src/SDTLiquids.c */
#line 1 "src/SDTLiquids.c"

/* Upstream source: src/SDTLiquids.h */
#line 1 "src/SDTLiquids.h"

/* Already included: src/SDTCommonMacros.h */

#line 1 "src/SDTLiquids.h"


/* Already included: src/SDTJSON.h */

#line 2 "src/SDTLiquids.h"


/** @file SDTLiquids.h
@defgroup liquids SDTLiquids.h: Liquid sounds
Models and algorithms to simulate sounds generated by liquids: burbling,
splashing, dripping, filling, gushing etc.
@{ */

#ifndef SDT_LIQUIDS_H
#define SDT_LIQUIDS_H

#ifdef __cplusplus
extern "C" {
#endif

/** @defgroup bubbles Bubbles
The main responsible for acoustic emission in water and other liquids,
rather than the liquid mass on its own, is the gas trapped inside emerging
as a population of bubbles. From a physical point of view, a spherical bubble
acts as an exponentially decaying sinusoidal oscillator. Frequency, decay time
and relative amplitude of each bubble can be derived from its radius and depth.

When the bubble is formed close to the surface and therefore the effective mass
around the liquid is reduced, the oscillating frequency rises
and a characteristic ''blooping'' sound is generated. The amount of blooping can
be set as an independent parameter in the model.
@{ */

/** @brief Opaque data structure representing a bubble object */
typedef struct SDTBubble SDTBubble;

/** @brief Object constructor.
@return Pointer to the new instance */
extern SDTBubble *SDTBubble_new();

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTBubble_free(SDTBubble *x);

/** @brief Deep-copies a bouncing process.
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTBubble *SDTBubble_copy(SDTBubble *dest, const SDTBubble *src,
                                 unsigned char unsafe);

/** @brief Registers a bouncing process into the bouncing processes list with a
unique ID.
@param[in] x Bubble instance to register
@param[in] key Unique ID assigned to the bouncing process instance
@return Zero on success, otherwise one */
extern int SDT_registerBubble(SDTBubble *x, const char *key);

/** @brief Queries the bouncing processes list by its unique ID.
If a bouncing process with the ID is present, a pointer to the bouncing process
is returned. Otherwise, a NULL pointer is returned.
@param[in] key Unique ID assigned to the bouncing process instance
@return Bubble instance pointer */
extern SDTBubble *SDT_getBubble(const char *key);

/** @brief Unregisters a bouncing process from the bouncing processes list. If a
bouncing process with the given ID is present, it is unregistered from the list.
@param[in] key Unique ID of the bouncing process instance to unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterBubble(const char *key);

/** @brief Gets the bubble radius.
@return Radius of the bubble */
extern double SDTBubble_getRadius(const SDTBubble *x);

/** @brief Gets the amount of blooping.
@return Amount of blooping of the bubble */
extern double SDTBubble_getRiseFactor(const SDTBubble *x);

/** @brief Gets the bubble depth.
@return Depth of the bubble */
extern double SDTBubble_getDepth(const SDTBubble *x);

/** @brief Represent a bouncing process as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTBubble_toJSON(const SDTBubble *x);

/** @brief Initialize a bouncing process from a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern SDTBubble *SDTBubble_fromJSON(const json_value *x);

/** @brief Set parameters of a bouncing process from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTBubble *SDTBubble_setParams(SDTBubble *x, const json_value *j,
                                      unsigned char unsafe);

/** @brief Sets the bubble radius.
@param[in] f Bubble radius, in m [0.00015, 0.150] */
extern void SDTBubble_setRadius(SDTBubble *x, double f);

/** @brief Sets the bubble depth.
@param[in] f Bubble depth [0, 1]. 0 means very deep, 1 means touching the
surface. */
extern void SDTBubble_setDepth(SDTBubble *x, double f);

/** @brief Sets the amount of blooping.
@param[in] f Rise factor, positive scalar. Typical value for bubbles in water =
0.1 */
extern void SDTBubble_setRiseFactor(SDTBubble *x, double f);

/** @brief DEPRECATED: Use #SDTBubble_trigger, instead */
extern void SDTBubble_update(SDTBubble *x) __attribute__((deprecated(
    "SDTBubble_update() has been renamed SDTBubble_trigger() "
    "to be consistent with other types in the SDT library and avoid "
    "confusion with the usual behaviour of SDT*_update() functions.")));

/** @brief Triggers a new bubble */
extern void SDTBubble_trigger(SDTBubble *x);

/** @brief Sets bubble amplitude to the maximum instead of computing it from
 * radius and depth. */
extern void SDTBubble_normAmp(SDTBubble *x);

/** @brief Signal processing routine.
Call this function at sample rate to obtain a bubble sound.
@return Output sample */
extern double SDTBubble_dsp(SDTBubble *x);

/** @} */

/** @defgroup fluidflow Fluid flow
Rich and complex liquid sound simulations can be generated
through a stochastic population of bubbles, modeled by a sinusoidal oscillator
bank with each voice modulated in amplitude and frequency according to desired
probability distributions. A simple stochastic algorithm controls the behavior
of the bubble population: Bubble generation rate follows a Bernoulli process,
while radius and depth for each new bubble are chosen at random.
To limit the presence of sudden peaks and glitches, voices are updated based on
their age: The bubble with the lowest amplitude gets "killed" in favor of the
new one.
@{ */

/** @brief Opaque data structure representing a fluid flow object */
typedef struct SDTFluidFlow SDTFluidFlow;

#define SDT_FLUIDFLOW_NBUBBLES_DEFAULT 64

/** @brief Object constructor.
@param[in] Number of voices in the oscillator bank
@return Pointer to the new instance */
extern SDTFluidFlow *SDTFluidFlow_new(int nBubbles);

/** @brief Object destructor.
@param[in] x Poiter to the instance to destroy */
extern void SDTFluidFlow_free(SDTFluidFlow *x);

/** @brief Deep-copies an fluid flow.
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTFluidFlow *SDTFluidFlow_copy(SDTFluidFlow *dest,
                                       const SDTFluidFlow *src,
                                       unsigned char unsafe);

/** @brief Registers a fluid flow into the fluid flows list with a unique ID.
@param[in] x FluidFlow instance to register
@param[in] key Unique ID assigned to the fluid flow instance
@return Zero on success, otherwise one */
extern int SDT_registerFluidFlow(SDTFluidFlow *x, const char *key);

/** @brief Queries the fluid flows list by its unique ID.
If an fluid flow with the ID is present, a pointer to the fluid flow is
returned. Otherwise, a NULL pointer is returned.
@param[in] key Unique ID assigned to the fluid flow instance
@return FluidFlow instance pointer */
extern SDTFluidFlow *SDT_getFluidFlow(const char *key);

/** @brief Unregisters an fluid flow from the fluid flows list.
If an fluid flow with the given ID is present, it is unregistered from the list.
@param[in] key Unique ID of the fluid flow instance to
unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterFluidFlow(const char *key);

/** @brief Gets the number of bubbles.
@return Number of voices in the oscillator bank */
extern int SDTFluidFlow_getNBubbles(const SDTFluidFlow *x);

/** @brief Gets the minimum radius for the bubble population.
@return Minimum radius of the generated bubbles, in m [0.00015, 0.150] */
extern double SDTFluidFlow_getMinRadius(const SDTFluidFlow *x);

/** @brief Gets the maximum radius for the bubble population.
@return Maximum radius of the generated bubbles, in m [0.00015, 0.150] */
extern double SDTFluidFlow_getMaxRadius(const SDTFluidFlow *x);

/** @brief Gets the gamma factor for the radius assignment
@return Radius gamma factor. O to 1 = bigger bubbles, > 1 = smaller bubbles */
extern double SDTFluidFlow_getExpRadius(const SDTFluidFlow *x);

/** @brief Gets the minimum depth value for the bubble population.
@return Minimum depth value of the generated bubbles, [0, 1] */
extern double SDTFluidFlow_getMinDepth(const SDTFluidFlow *x);

/** @brief Gets the maximum depth value for the bubble population.
@return Maximum depth value of the generated bubbles, [0, 1] */
extern double SDTFluidFlow_getMaxDepth(const SDTFluidFlow *x);

/** @brief Gets the gamma factor for the depth assignment
@return Depth gamma factor. O to 1 = shallower bubbles, > 1 = deeper
bubbles */
extern double SDTFluidFlow_getExpDepth(const SDTFluidFlow *x);

/** @brief Gets the amount of blooping for the bubble population
@return Rise factor. Typical value for water = 0.1 */
extern double SDTFluidFlow_getRiseFactor(const SDTFluidFlow *x);

/** @brief Bubbles deeper than this threshold do not rise in frequency
@return Rise cutoff, [0, 1] */
extern double SDTFluidFlow_getRiseCutoff(const SDTFluidFlow *x);

/** @brief Gets the amount of generated bubbles per second.
@return Average number of bubbles per second */
extern double SDTFluidFlow_getAvgRate(const SDTFluidFlow *x);

/** @brief Represent a fluid flow as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTFluidFlow_toJSON(const SDTFluidFlow *x);

/** @brief Initialize a fluid flow from a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern SDTFluidFlow *SDTFluidFlow_fromJSON(const json_value *x);

/** @brief Set parameters of a fluid flow from a JSON object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTFluidFlow *SDTFluidFlow_setParams(SDTFluidFlow *x,
                                            const json_value *j,
                                            unsigned char unsafe);

/** @brief Sets the number of bubbles.
@param[in] f Number of voices in the oscillator bank */
extern void SDTFluidFlow_setNBubbles(SDTFluidFlow *x, int f);

/** @brief Sets the minimum radius for the bubble population.
@param[in] f Minimum radius of the generated bubbles, in m [0.00015, 0.150] */
extern void SDTFluidFlow_setMinRadius(SDTFluidFlow *x, double f);

/** @brief Sets the maximum radius for the bubble population.
@param[in] f Maximum radius of the generated bubbles, in m [0.00015, 0.150] */
extern void SDTFluidFlow_setMaxRadius(SDTFluidFlow *x, double f);

/** @brief Sets the gamma factor for the radius assignment
@param[in] f Radius gamma factor. O to 1 = bigger bubbles, > 1 = smaller bubbles
*/
extern void SDTFluidFlow_setExpRadius(SDTFluidFlow *x, double f);

/** @brief Sets the minimum depth value for the bubble population.
@param[in] f Minimum depth value of the generated bubbles, [0, 1] */
extern void SDTFluidFlow_setMinDepth(SDTFluidFlow *x, double f);

/** @brief Sets the maximum depth value for the bubble population.
@param[in] f Maximum depth value of the generated bubbles, [0, 1] */
extern void SDTFluidFlow_setMaxDepth(SDTFluidFlow *x, double f);

/** @brief Sets the gamma factor for the depth assignment
@param[in] f Depth gamma factor. O to 1 = shallower bubbles, > 1 = deeper
bubbles */
extern void SDTFluidFlow_setExpDepth(SDTFluidFlow *x, double f);

/** @brief Sets the amount of blooping for the bubble population
@param[in] f Rise factor. Typical value for water = 0.1 */
extern void SDTFluidFlow_setRiseFactor(SDTFluidFlow *x, double f);

/** @brief Bubbles deeper than this threshold do not rise in frequency
@param[in] f Rise cutoff, [0, 1] */
extern void SDTFluidFlow_setRiseCutoff(SDTFluidFlow *x, double f);

/** @brief Sets the amount of generated bubbles per second.
@param[in] f Average number of bubbles per second */
extern void SDTFluidFlow_setAvgRate(SDTFluidFlow *x, double f);

/** @brief Signal processing routine.
Call this function at sample rate to obtain a liquid sound.
@return Output sample */
extern double SDTFluidFlow_dsp(SDTFluidFlow *x);

/** @} */

#ifdef __cplusplus
};
#endif

#endif

/** @} */
#line 1 "src/SDTLiquids.c"


#include <math.h>
#include <stdlib.h>

/* Already included: src/SDTCommon.h */

#line 6 "src/SDTLiquids.c"


/* Already included: src/SDTFilters.h */

#line 7 "src/SDTLiquids.c"


/* Already included: src/SDTStructs.h */

#line 8 "src/SDTLiquids.c"


#define MIN_RADIUS 0.00015
#define MAX_RADIUS 0.150
#define MAX_EXP 10.0
#define MAX_RISE 3.0
#define MAX_RATE 100000.0

struct SDTBubble {
  double radius, depth, riseFactor, amp, decay, gain, phaseStep, phaseRise,
      phase, out, lastOut;
};

SDTBubble *SDTBubble_new() {
  SDTBubble *x;

  x = (SDTBubble *)malloc(sizeof(SDTBubble));
  x->radius = 1.0;
  x->depth = 1.0;
  x->riseFactor = 0.0;
  x->amp = 0.0;
  x->decay = 0.0;
  x->gain = 0.0;
  x->phaseStep = 0.0;
  x->phaseRise = 0.0;
  x->phase = 0.0;
  x->out = 0.0;
  x->lastOut = 0.0;
  return x;
}

void SDTBubble_free(SDTBubble *x) { free(x); }

_SDT_COPY_FUNCTION(Bubble)

_SDT_HASHMAP_FUNCTIONS(Bubble)

json_value *SDTBubble_toJSON(const SDTBubble *x) {
  json_value *obj = json_object_new(0);
  json_object_push(obj, "radius", json_double_new(SDTBubble_getRadius(x)));
  json_object_push(obj, "riseFactor",
                   json_double_new(SDTBubble_getRiseFactor(x)));
  json_object_push(obj, "depth", json_double_new(SDTBubble_getDepth(x)));
  return obj;
}

SDTBubble *SDTBubble_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;
  SDTBubble *y = SDTBubble_new();
  return SDTBubble_setParams(y, x, 0);
}

SDTBubble *SDTBubble_setParams(SDTBubble *x, const json_value *j,
                               unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_DOUBLE_FROM_JSON(Bubble, x, j, Radius, radius);
  _SDT_SET_DOUBLE_FROM_JSON(Bubble, x, j, RiseFactor, riseFactor);
  _SDT_SET_DOUBLE_FROM_JSON(Bubble, x, j, Depth, depth);

  return x;
}

double SDTBubble_getRadius(const SDTBubble *x) { return x->radius; }

double SDTBubble_getRiseFactor(const SDTBubble *x) { return x->riseFactor; }

double SDTBubble_getDepth(const SDTBubble *x) { return x->depth; }

void SDTBubble_setRadius(SDTBubble *x, double f) {
  x->radius = SDT_fclip(f, MIN_RADIUS, MAX_RADIUS);
}

void SDTBubble_setDepth(SDTBubble *x, double f) {
  x->depth = SDT_fclip(f, 0.0, 1.0);
}

void SDTBubble_setRiseFactor(SDTBubble *x, double f) {
  x->riseFactor = SDT_fclip(f, 0.0, MAX_RISE);
}

void SDTBubble_update(SDTBubble *x) { return SDTBubble_trigger(x); }

void SDTBubble_trigger(SDTBubble *x) {
  double pRadius;

  x->lastOut = x->out;
  pRadius = x->radius * sqrt(x->radius);
  x->amp = 17.2133 * pRadius * x->depth;
  x->decay = 0.13 / x->radius + 0.0072 / pRadius;
  x->gain = exp(-x->decay * SDT_timeStep);
  x->phaseStep = 3.0 / x->radius * SDT_timeStep;
  x->phaseRise = x->phaseStep * x->decay * x->riseFactor * SDT_timeStep;
  x->phase = 0.0;
}

void SDTBubble_normAmp(SDTBubble *x) { x->amp = 1.0; }

double SDTBubble_dsp(SDTBubble *x) {
  double alpha;

  if (x->amp < SDT_QUIET && x->phase > 1.0) return 0.0;
  alpha = x->phase < 1.0 ? x->phase : 1.0;
  x->out =
      (1.0 - alpha) * x->lastOut + alpha * x->amp * sin(SDT_TWOPI * x->phase);
  x->phase += x->phaseStep;
  x->phaseStep += x->phaseRise;
  x->amp *= x->gain;
  return x->out;
}

//-------------------------------------------------------------------------------------//

struct SDTFluidFlow {
  SDTBubble **bubbles;
  double minRadius, maxRadius, expRadius, minDepth, maxDepth, expDepth,
      riseFactor, riseCutoff, avgRate, success, gain;
  int nBubbles;
};

SDTFluidFlow *SDTFluidFlow_new(int nBubbles) {
  SDTFluidFlow *x;
  int i;

  x = (SDTFluidFlow *)malloc(sizeof(SDTFluidFlow));
  x->bubbles = (SDTBubble **)malloc(nBubbles * sizeof(SDTBubble *));
  for (i = 0; i < nBubbles; i++) {
    x->bubbles[i] = SDTBubble_new();
  }
  x->minRadius = 0.00015;
  x->maxRadius = 0.015;
  x->expRadius = 1.0;
  x->minDepth = 0.0;
  x->maxDepth = 1.0;
  x->expDepth = 1.0;
  x->riseFactor = 0.1;
  x->riseCutoff = 0.9;
  x->avgRate = 0.0;
  x->success = 0.0;
  x->gain = 1.0;
  x->nBubbles = nBubbles;

  return x;
}

void SDTFluidFlow_free(SDTFluidFlow *x) {
  int i;

  for (i = 0; i < x->nBubbles; i++) {
    SDTBubble_free(x->bubbles[i]);
  }
  free(x->bubbles);
  free(x);
}

void SDTFluidFlow_setNBubbles(SDTFluidFlow *x, int f) {
  for (unsigned int i = 0; i < x->nBubbles; i++) SDTBubble_free(x->bubbles[i]);
  free(x->bubbles);
  x->nBubbles = f;
  x->bubbles = (SDTBubble **)malloc(x->nBubbles * sizeof(SDTBubble *));
  for (unsigned int i = 0; i < x->nBubbles; i++)
    x->bubbles[i] = SDTBubble_new();
}

_SDT_COPY_FUNCTION(FluidFlow)

_SDT_HASHMAP_FUNCTIONS(FluidFlow)

json_value *SDTFluidFlow_toJSON(const SDTFluidFlow *x) {
  json_value *obj = json_object_new(0);

  json_object_push(obj, "nBubbles",
                   json_integer_new(SDTFluidFlow_getNBubbles(x)));
  json_object_push(obj, "avgRate", json_double_new(SDTFluidFlow_getAvgRate(x)));
  json_object_push(obj, "minRadius",
                   json_double_new(SDTFluidFlow_getMinRadius(x)));
  json_object_push(obj, "maxRadius",
                   json_double_new(SDTFluidFlow_getMaxRadius(x)));
  json_object_push(obj, "expRadius",
                   json_double_new(SDTFluidFlow_getExpRadius(x)));
  json_object_push(obj, "minDepth",
                   json_double_new(SDTFluidFlow_getMinDepth(x)));
  json_object_push(obj, "maxDepth",
                   json_double_new(SDTFluidFlow_getMaxDepth(x)));
  json_object_push(obj, "expDepth",
                   json_double_new(SDTFluidFlow_getExpDepth(x)));
  json_object_push(obj, "riseFactor",
                   json_double_new(SDTFluidFlow_getRiseFactor(x)));
  json_object_push(obj, "riseCutoff",
                   json_double_new(SDTFluidFlow_getRiseCutoff(x)));
  return obj;
}

SDTFluidFlow *SDTFluidFlow_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;

  unsigned int nBubbles = SDT_FLUIDFLOW_NBUBBLES_DEFAULT;
  _SDT_GET_PARAM_FROM_JSON(nBubbles, x, nBubbles, integer);

  SDTFluidFlow *y = SDTFluidFlow_new(nBubbles);
  return SDTFluidFlow_setParams(y, x, 0);
}

SDTFluidFlow *SDTFluidFlow_setParams(SDTFluidFlow *x, const json_value *j,
                                     unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_UNSAFE_PARAM_FROM_JSON(FluidFlow, x, j, NBubbles, nBubbles, integer,
                                  unsafe);

  _SDT_SET_DOUBLE_FROM_JSON(FluidFlow, x, j, AvgRate, avgRate);
  _SDT_SET_DOUBLE_FROM_JSON(FluidFlow, x, j, MinRadius, minRadius);
  _SDT_SET_DOUBLE_FROM_JSON(FluidFlow, x, j, MaxRadius, maxRadius);
  _SDT_SET_DOUBLE_FROM_JSON(FluidFlow, x, j, ExpRadius, expRadius);
  _SDT_SET_DOUBLE_FROM_JSON(FluidFlow, x, j, MinDepth, minDepth);
  _SDT_SET_DOUBLE_FROM_JSON(FluidFlow, x, j, MaxDepth, maxDepth);
  _SDT_SET_DOUBLE_FROM_JSON(FluidFlow, x, j, ExpDepth, expDepth);
  _SDT_SET_DOUBLE_FROM_JSON(FluidFlow, x, j, RiseFactor, riseFactor);
  _SDT_SET_DOUBLE_FROM_JSON(FluidFlow, x, j, RiseCutoff, riseCutoff);

  return x;
}

int SDTFluidFlow_getNBubbles(const SDTFluidFlow *x) { return x->nBubbles; }

double SDTFluidFlow_getAvgRate(const SDTFluidFlow *x) { return x->avgRate; }

double SDTFluidFlow_getMinRadius(const SDTFluidFlow *x) { return x->minRadius; }

double SDTFluidFlow_getMaxRadius(const SDTFluidFlow *x) { return x->maxRadius; }

double SDTFluidFlow_getExpRadius(const SDTFluidFlow *x) { return x->expRadius; }

double SDTFluidFlow_getMinDepth(const SDTFluidFlow *x) { return x->minDepth; }

double SDTFluidFlow_getMaxDepth(const SDTFluidFlow *x) { return x->maxDepth; }

double SDTFluidFlow_getExpDepth(const SDTFluidFlow *x) { return x->expDepth; }

double SDTFluidFlow_getRiseFactor(const SDTFluidFlow *x) {
  return x->riseFactor;
}

double SDTFluidFlow_getRiseCutoff(const SDTFluidFlow *x) {
  return x->riseCutoff;
}

void SDTFluidFlow_setMinRadius(SDTFluidFlow *x, double f) {
  x->minRadius = SDT_fclip(f, MIN_RADIUS, x->maxRadius);
}

void SDTFluidFlow_setMaxRadius(SDTFluidFlow *x, double f) {
  x->maxRadius = SDT_fclip(f, x->minRadius, MAX_RADIUS);
  x->gain = MAX_RADIUS / x->maxRadius;
}

void SDTFluidFlow_setExpRadius(SDTFluidFlow *x, double f) {
  x->expRadius = SDT_fclip(f, 0.0, MAX_EXP);
}

void SDTFluidFlow_setMinDepth(SDTFluidFlow *x, double f) {
  x->minDepth = SDT_fclip(f, 0.0, x->maxDepth);
}

void SDTFluidFlow_setMaxDepth(SDTFluidFlow *x, double f) {
  x->maxDepth = SDT_fclip(f, x->minDepth, 1.0);
}

void SDTFluidFlow_setExpDepth(SDTFluidFlow *x, double f) {
  x->expDepth = SDT_fclip(f, 0.0, MAX_EXP);
}

void SDTFluidFlow_setRiseFactor(SDTFluidFlow *x, double f) {
  x->riseFactor = SDT_fclip(f, 0.0, MAX_RISE);
}

void SDTFluidFlow_setRiseCutoff(SDTFluidFlow *x, double f) {
  x->riseCutoff = SDT_fclip(f, 0.0, 1.0);
}

void SDTFluidFlow_setAvgRate(SDTFluidFlow *x, double f) {
  x->avgRate = SDT_fclip(f, 0.0, MAX_RATE);
  x->success = x->avgRate * SDT_timeStep;
}

double SDTFluidFlow_dsp(SDTFluidFlow *x) {
  SDTBubble *bubble;
  double minAmp, radius, depth, riseFactor, result;
  int i;

  if (SDT_frand() < x->success) {
    minAmp = x->bubbles[0]->amp;
    bubble = x->bubbles[0];
    for (i = 1; i < x->nBubbles; i++) {
      if (x->bubbles[i]->amp < minAmp) {
        minAmp = x->bubbles[i]->amp;
        bubble = x->bubbles[i];
      }
    }
    radius = SDT_scale(rand(), 0.0, RAND_MAX, x->minRadius, x->maxRadius,
                       x->expRadius);
    depth =
        SDT_scale(rand(), 0.0, RAND_MAX, x->minDepth, x->maxDepth, x->expDepth);
    riseFactor = depth > x->riseCutoff ? x->riseFactor : 0.0;
    SDTBubble_setRadius(bubble, radius);
    SDTBubble_setDepth(bubble, depth);
    SDTBubble_setRiseFactor(bubble, riseFactor);
    SDTBubble_trigger(bubble);
  }
  result = 0.0;
  for (i = 0; i < x->nBubbles; i++) {
    result += SDTBubble_dsp(x->bubbles[i]);
  }
  result *= x->gain;
  return result;
}

/* Preserve this upstream unit allocation macro scope. */
#pragma push_macro("malloc")
#undef malloc
#pragma push_macro("calloc")
#undef calloc
#pragma push_macro("free")
#undef free

/* Upstream source: src/SDTMemoryTrack.c */
#line 1 "src/SDTMemoryTrack.c"
#define SDT_MEMORYTRACK_INCLUDE

/* Already included: src/SDTCommon.h */

#line 2 "src/SDTMemoryTrack.c"

#undef SDT_MEMORYTRACK_INCLUDE

#include <stdlib.h>
#include <string.h>

// Compile in debug mode only
#ifdef SDT_DEBUG

// --- Doubly-linked list -----------------------------------------------------
typedef struct SDTDLLNode {
  void* ptr;
  void* prev;
  void* next;
} SDTDLLNode;

static SDTDLLNode* SDTDLLNode_new(void* ptr) {
  SDTDLLNode* n = (SDTDLLNode*)malloc(sizeof(SDTDLLNode));
  n->ptr = ptr;
  n->next = (void*)0;
  n->prev = (void*)0;
  return n;
}

static void SDTDLLNode_free(SDTDLLNode* n, void (*free_func)(void*)) {
  if (free_func && n->ptr) free_func(n->ptr);
  free(n);
}

static void SDTDLLNode_setNext(SDTDLLNode* n, SDTDLLNode* next) {
  n->next = next;
}

static void SDTDLLNode_setPrev(SDTDLLNode* n, SDTDLLNode* prev) {
  n->prev = prev;
}

static SDTDLLNode* SDTDLLNode_getNext(const SDTDLLNode* n) {
  return (SDTDLLNode*)n->next;
}

static SDTDLLNode* SDTDLLNode_getPrev(const SDTDLLNode* n) {
  return (SDTDLLNode*)n->prev;
}

typedef struct SDTDoublyLinkedList {
  // Top is last pushed
  SDTDLLNode* top;
} SDTDoublyLinkedList;

static SDTDoublyLinkedList* SDTDoublyLinkedList_new() {
  SDTDoublyLinkedList* llist =
      (SDTDoublyLinkedList*)malloc(sizeof(SDTDoublyLinkedList));
  llist->top = (SDTDLLNode*)0;
  return llist;
}

static SDTDLLNode* SDTDoublyLinkedList_getTop(SDTDoublyLinkedList* llist) {
  return llist->top;
}

static void SDTDoublyLinkedList_push(SDTDoublyLinkedList* llist,
                                     SDTDLLNode* n) {
  if (llist->top) llist->top->next = n;
  n->prev = llist->top;
  llist->top = n;
}

static SDTDLLNode* SDTDoublyLinkedList_popPtr(SDTDoublyLinkedList* llist,
                                              const void* ptr) {
  SDTDLLNode* node;
  for (node = llist->top; node; node = SDTDLLNode_getPrev(node))
    if (node->ptr == ptr) {
      SDTDLLNode* prev = SDTDLLNode_getPrev(node);
      SDTDLLNode* next = SDTDLLNode_getNext(node);

      if (next)
        SDTDLLNode_setPrev(next, prev);
      else
        llist->top = prev;
      if (prev) SDTDLLNode_setNext(prev, next);
      SDTDLLNode_setPrev(node, (SDTDLLNode*)0);
      SDTDLLNode_setNext(node, (SDTDLLNode*)0);

      return node;
    }
  return (SDTDLLNode*)0;
}

static void SDTDoublyLinkedList_free(SDTDoublyLinkedList* llist,
                                     void (*free_func)(void*)) {
  while (llist->top)
    SDTDLLNode_free(SDTDoublyLinkedList_popPtr(llist, llist->top->ptr),
                    free_func);
  free(llist);
}

static size_t SDTDoublyLinkedList_getLength(const SDTDoublyLinkedList* llist) {
  size_t size = 0;
  if (llist)
    for (SDTDLLNode* node = llist->top; node;
         node = SDTDLLNode_getPrev(node), ++size)
      ;
  return size;
}
// ----------------------------------------------------------------------------

// --- Memory allocation info -------------------------------------------------
typedef struct SDTMallocInfo {
  void* ptr;
  size_t size;
  unsigned char size_valid;
  char* file;
  unsigned int line;
  char* func;
} SDTMallocInfo;

static SDTMallocInfo* SDTMallocInfo_new(void* ptr, size_t size,
                                        unsigned char size_valid,
                                        const char* file, unsigned int line,
                                        const char* func) {
  SDTMallocInfo* minfo = (SDTMallocInfo*)malloc(sizeof(SDTMallocInfo));
  minfo->ptr = ptr;
  minfo->size = size;
  minfo->size_valid = size_valid;
  minfo->file = (char*)malloc(strlen(file) + 1);
  strcpy(minfo->file, file);
  minfo->line = line;
  minfo->func = (char*)malloc(strlen(func) + 1);
  strcpy(minfo->func, func);
  return minfo;
}

static void SDTMallocInfo_free(SDTMallocInfo* minfo) {
  free(minfo->file);
  free(minfo->func);
  free(minfo);
}
// ----------------------------------------------------------------------------

static SDTDoublyLinkedList* heap_dll = (SDTDoublyLinkedList*)0;

size_t _SDT_currentArena() {
  size_t arena = 0;
  if (heap_dll)
    for (SDTDLLNode* node = SDTDoublyLinkedList_getTop(heap_dll); node;
         node = SDTDLLNode_getPrev(node))
      arena += ((SDTMallocInfo*)node->ptr)->size;
  return arena;
}

size_t _SDT_currentArenaLength() {
  return SDTDoublyLinkedList_getLength(heap_dll);
}

static void _SDT_resetArenaHelper_SDTMallocInfo_free(void* ptr) {
  SDTMallocInfo_free((SDTMallocInfo*)ptr);
}

void _SDT_resetArena() {
  if (heap_dll)
    SDTDoublyLinkedList_free(heap_dll,
                             &_SDT_resetArenaHelper_SDTMallocInfo_free);
  heap_dll = (SDTDoublyLinkedList*)0;
}

int _SDT_arenaWarnNonEmpty() {
  int r = 0;
  if (!heap_dll) return r;
  SDTMallocInfo* minfo;
  for (SDTDLLNode* node = SDTDoublyLinkedList_getTop(heap_dll); node;
       node = SDTDLLNode_getPrev(node)) {
    r = 1;
#ifdef SDT_WARN
    minfo = (SDTMallocInfo*)node->ptr;
    SDT_log(SDT_LOG_LEVEL_WARN, minfo->file, minfo->line, minfo->func,
            "Memory not freed! %p\n", minfo->ptr);
#endif
  }
  return r;
}

void* _SDT_mallocTrack(size_t size, const char* file, unsigned int line,
                       const char* func) {
  void* p = malloc(size);
  if (!heap_dll) heap_dll = SDTDoublyLinkedList_new();
  SDTDoublyLinkedList_push(heap_dll, SDTDLLNode_new(SDTMallocInfo_new(
                                         p, size, 1, file, line, func)));
  SDT_ONLY_IN_LEVEL(
      VERBOSE,
      SDT_log(SDT_LOG_LEVEL_VERBOSE, file, line, func,
              "Arena: %li B\t[%li objs]\tAllocated: %p -> %li B\n",
              _SDT_currentArena(), _SDT_currentArenaLength(), p, size);)
  return p;
}

void* _SDT_callocTrack(size_t count, size_t size, const char* file,
                       unsigned int line, const char* func) {
  void* p = calloc(count, size);
  size *= count;
  if (!heap_dll) heap_dll = SDTDoublyLinkedList_new();
  SDTDoublyLinkedList_push(heap_dll, SDTDLLNode_new(SDTMallocInfo_new(
                                         p, size, 1, file, line, func)));
  SDT_ONLY_IN_LEVEL(
      VERBOSE,
      SDT_log(SDT_LOG_LEVEL_VERBOSE, file, line, func,
              "Arena: %li B\t[%li objs]\tAllocated: %p -> %li B\n",
              _SDT_currentArena(), _SDT_currentArenaLength(), p, size);)
  return p;
}

void _SDT_freeTrack(void* p, const char* file, unsigned int line,
                    const char* func) {
  SDTDLLNode* n = (SDTDLLNode*)0;
  SDTMallocInfo* minfo = (SDTMallocInfo*)0;
  if (heap_dll)
    for (n = SDTDoublyLinkedList_getTop(heap_dll); n;
         n = SDTDLLNode_getPrev(n)) {
      minfo = (SDTMallocInfo*)n->ptr;
      if (minfo->ptr == p) {
        SDTDoublyLinkedList_popPtr(heap_dll, minfo);
        break;
      }
    }

  if (n) SDTDLLNode_free(n, 0);
  if (minfo) {
    SDT_ONLY_IN_LEVEL(VERBOSE,
                      SDT_log(SDT_LOG_LEVEL_VERBOSE, file, line, func,
                              "Freeing memory allocated in %s:%li %s()\n",
                              minfo->file, minfo->line, minfo->func);)
  }

  free(p);

  if (minfo) {
    if (!_SDT_currentArenaLength()) _SDT_resetArena();
    SDT_ONLY_IN_LEVEL(
        VERBOSE, SDT_log(SDT_LOG_LEVEL_VERBOSE, file, line, func,
                         "Arena: %li B\t[%li objs]\tFreed:     %p -> %li B\n",
                         _SDT_currentArena(), _SDT_currentArenaLength(), p,
                         minfo->size);)
    SDTMallocInfo_free(minfo);
  } else {
    SDT_ONLY_IN_LEVEL(
        VERBOSE,
        SDT_log(SDT_LOG_LEVEL_VERBOSE, file, line, func,
                "Arena: %li B\t[%li objs]\tFreed:     %p (untracked)\n",
                _SDT_currentArena(), _SDT_currentArenaLength());)
  }
}

#endif

#pragma pop_macro("free")

#pragma pop_macro("calloc")

#pragma pop_macro("malloc")

/* Upstream source: src/SDTMotor.c */
#line 1 "src/SDTMotor.c"

/* Upstream source: src/SDTMotor.h */
#line 1 "src/SDTMotor.h"

/* Already included: src/SDTCommonMacros.h */

#line 1 "src/SDTMotor.h"


/* Already included: src/SDTJSON.h */

#line 2 "src/SDTMotor.h"


/** @file SDTMotor.h
@defgroup motor SDTMotor.h: Combustion engines
From a mechanical point of view, an internal combustion engine converts chemical
energy into kinetic energy by means of a series of controlled explosions. From
an acoustical point of view, the previously described setup is basically a set
of resonating pipes, excited by the explosions happening in the combustion
chambers. Resonances happening inside intake pipes, cylinders, exhaust
collectors, exhaust pipe, exhaust muffler and final outlet are simulated by
means of digital waveguides, whose inputs, lengths and feedback gains are
controlled by a physical model of the engine operation cycle representing the
behavior of the engine block. Four mechanical components are simulated: Piston
motion, fuel ignition, intake valves operation and exhaust valves operation. The
model provides also a simulation of exhaust backfiring, a phenomenon which
occurs especially in sports or muscle cars, where the very rich fuel mixture
sometimes doesn't burn completely in the cylinders and self ignites later in the
hotter parts of the exhaust system.
@{ */

#ifndef SDT_MOTOR_H
#define SDT_MOTOR_H

#ifdef __cplusplus
extern "C" {
#endif

/** @brief Opaque data structure representing a combustion engine object */
typedef struct SDTMotor SDTMotor;

#define SDT_MOTOR_MAXDELAY_DEFAULT 44100

/** @brief Object constructor.
@param[in] maxDelay Maximum delay time, in samples
@return Pointer to the new instance */
extern SDTMotor *SDTMotor_new(long maxDelay);

/** @brief Object destructor.
@param[in] x Pointer to the instance to destroy */
extern void SDTMotor_free(SDTMotor *x);

/** @brief Deep-copies a combustion engine model.
@param[in] dest Pointer to the instance to modify
@param[in] src Pointer to the instance to copy
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTMotor *SDTMotor_copy(SDTMotor *dest, const SDTMotor *src,
                               unsigned char unsafe);

/** @brief Registers a combustion engine model into the combustion engine models
list with a unique ID.
@param[in] x Motor instance to register
@param[in] key Unique ID assigned to the combustion engine model instance
@return Zero on success, otherwise one */
extern int SDT_registerMotor(SDTMotor *x, const char *key);

/** @brief Queries the combustion engine models list by its unique ID.
If a combustion engine model with the ID is present, a pointer to the
combustion engine model is returned. Otherwise, a NULL pointer is
returned.
@param[in] key Unique ID assigned to the combustion engine model instance
@return Motor instance pointer */
extern SDTMotor *SDT_getMotor(const char *key);

/** @brief Unregisters a combustion engine model from the combustion engine
models list. If a combustion engine model with the given ID is present, it is
unregistered from the list.
@param[in] key Unique ID of the combustion engine model instance to
unregister
@return Zero on success, otherwise one */
extern int SDT_unregisterMotor(const char *key);

/** @brief Gets the Revolutions Per Minute (RPM) of the engine.
@return RPM value */
extern double SDTMotor_getRpm(const SDTMotor *x);

/** @brief Gets the maximum delay time.
@return Maximum delay time, in samples */
extern long SDTMotor_getMaxDelay(const SDTMotor *x);

/** @brief Gets the cycle type.
@return Zero for four-stroke and non-zero for two-stroke */
extern double SDTMotor_getCycle(const SDTMotor *x);

/** @brief Gets the throttle load.
@return Throttle load */
extern double SDTMotor_getThrottle(const SDTMotor *x);

/** @brief Gets the number of cylinders in the engine block.
@return Number of cylinders */
extern int SDTMotor_getNCylinders(const SDTMotor *x);

/** @brief Gets the size of each single cylinder.
@return Cylinder volume, in cc */
extern double SDTMotor_getCylinderSize(const SDTMotor *x);

/** @brief Gets the compression ratio of the engine.
@return Compression ratio */
extern double SDTMotor_getCompressionRatio(const SDTMotor *x);

/** @brief Gets the width of the ignition pulse,
compared to a full operation cycle.
@return Ignition time */
extern double SDTMotor_getSparkTime(const SDTMotor *x);

/** @brief Gets the amount of irregularity in the operation cycle.
@return Cycle asymmetry */
extern double SDTMotor_getAsymmetry(const SDTMotor *x);

/** @brief Gets the amount of backfiring when the engine revs down.
@return Chance of backfiring [0,1] */
extern double SDTMotor_getBackfire(const SDTMotor *x);

/** @brief Gets the average length of the intake pipes.
@return Intake size, in m */
extern double SDTMotor_getIntakeSize(const SDTMotor *x);

/** @brief Gets the average length of the extractor pipes.
@return Extractor size, in m */
extern double SDTMotor_getExtractorSize(const SDTMotor *x);

/** @brief Gets the length of the main exhaust pipe.
@return Exhaust size, in m */
extern double SDTMotor_getExhaustSize(const SDTMotor *x);

/** @brief Gets the amount of expansion of the main exhaust pipe.
@return Exhaust expansion */
extern double SDTMotor_getExpansion(const SDTMotor *x);

/** @brief Gets the average length of the muffler chambers.
@return Muffler size, in m */
extern double SDTMotor_getMufflerSize(const SDTMotor *x);

/** @brief Gets the amount of energy dissipated by the muffler chambers.
@return Muffler feedback */
extern double SDTMotor_getMufflerFeedback(const SDTMotor *x);

/** @brief Gets the length of the exhaust outlet.
@return Outlet size, in m */
extern double SDTMotor_getOutletSize(const SDTMotor *x);

/** @brief Gets lowpass damping filter cutoff frequency.
@return Cutoff frequency, in hertz */
extern double SDTMotor_getDamp(const SDTMotor *x);

/** @brief Gets lowpass DC filter cutoff frequency.
@return Cutoff frequency, in hertz */
extern double SDTMotor_getDc(const SDTMotor *x);

/** @brief Represent an combustion engine model as a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern json_value *SDTMotor_toJSON(const SDTMotor *x);

/** @brief Initialize an combustion engine model from a JSON object.
@param[in] x Pointer to the instance
@return JSON object */
extern SDTMotor *SDTMotor_fromJSON(const json_value *x);

/** @brief Set parameters of an combustion engine model from a JSON
object.
@param[in] x Pointer to the instance
@param[in] j JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Pointer to destination instance */
extern SDTMotor *SDTMotor_setParams(SDTMotor *x, const json_value *j,
                                    unsigned char unsafe);

/** @brief Sets the maximum delay time.
@param[in] f Maximum delay time, in samples */
extern void SDTMotor_setMaxDelay(SDTMotor *x, long f);

/** @brief Sets the cycle type.
@param[in] f Zero for four-stroke and non-zero for two-stroke */
extern void SDTMotor_setCycle(SDTMotor *x, double f);

/** @brief Sets the Revolutions Per Minute (RPM) of the engine.
@param[in] f RPM value */
extern void SDTMotor_setRpm(SDTMotor *x, double f);

/** @brief Sets the throttle load.
@param[in] f Throttle load [0,1] */
extern void SDTMotor_setThrottle(SDTMotor *x, double f);

/** @brief Simulates the operation cycle of a four-stroke engine. */
extern void SDTMotor_setFourStroke(SDTMotor *x);

/** @brief Simulates the operation cycle of a two-stroke engine. */
extern void SDTMotor_setTwoStroke(SDTMotor *x);

/** @brief Sets the number of cylinders in the engine block.
@param[in] i Number of cylinders [1,12] */
extern void SDTMotor_setNCylinders(SDTMotor *x, int i);

/** @brief Sets the size of each single cylinder.
The total volume of the engine is this value multiplied by the number of
cylinders.
@param[in] f Cylinder volume, in cc */
extern void SDTMotor_setCylinderSize(SDTMotor *x, double f);

/** @brief Sets the compression ratio of the engine.
The compression ratio is computed dividing the cylinder volume at maximum
expansion (piston down) by its volume at maximum compression (piston up).
@param[in] f Compression ratio */
extern void SDTMotor_setCompressionRatio(SDTMotor *x, double f);

/** @brief Sets the width of the ignition pulse, compared to a full operation
cycle.
@param[in] f Ignition time [0,1] */
extern void SDTMotor_setSparkTime(SDTMotor *x, double f);

/** @brief Sets the amount of irregularity in the operation cycle.
@param[in] f Cycle asymmetry [0,1] */
extern void SDTMotor_setAsymmetry(SDTMotor *x, double f);

/** @brief Sets the amount of backfiring when the engine revs down.
@param[in] f Chance of backfiring [0,1] */
extern void SDTMotor_setBackfire(SDTMotor *x, double f);

/** @brief Sets the average length of the intake pipes.
@param[in] f Intake size, in m */
extern void SDTMotor_setIntakeSize(SDTMotor *x, double f);

/** @brief Sets the average length of the extractor pipes.
@param[in] f Extractor size, in m */
extern void SDTMotor_setExtractorSize(SDTMotor *x, double f);

/** @brief Sets the length of the main exhaust pipe.
@param[in] f Exhaust size, in m */
extern void SDTMotor_setExhaustSize(SDTMotor *x, double f);

/** @brief Sets the amount of expansion of the main exhaust pipe.
This is a feature commonly found in two-stroke engines, to avoid the passage
of fresh fuel mixture into the exhaust system.
@param[in] f Exhaust expansion [0,1] */
extern void SDTMotor_setExpansion(SDTMotor *x, double f);

/** @brief Sets the average length of the muffler chambers.
@param[in] f Muffler size, in m */
extern void SDTMotor_setMufflerSize(SDTMotor *x, double f);

/** @brief Sets the amount of energy dissipated by the muffler chambers.
@param[in] f Muffler feedback [0,1] */
extern void SDTMotor_setMufflerFeedback(SDTMotor *x, double f);

/** @brief Sets the length of the exhaust outlet.
@param[in] f Outlet size, in m */
extern void SDTMotor_setOutletSize(SDTMotor *x, double f);

/** @brief Sets lowpass damping filter cutoff frequency.
You should call #SDTMotor_update after this function.
@param[in] f Cutoff frequency, in hertz */
extern void SDTMotor_setDamp(SDTMotor *x, double f);

/** @brief Sets lowpass DC filter cutoff frequency.
You should call #SDTMotor_update after this function.
@param[in] f Cutoff frequency, in hertz */
extern void SDTMotor_setDc(SDTMotor *x, double f);

/** @brief Update filter coefficients.
Set all filter coefficients and update internal structure.
There is no need to call #SDTMotor_update separately.
@param[in] x Pointer to a SDTMotor instance */
extern void SDTMotor_setFilters(SDTMotor *x, double damp, double dc);

/** @brief Update filter coefficients.
Should be called after changing the sampling rate or any filter coefficient.
@param[in] x Pointer to a SDTMotor instance */
extern void SDTMotor_update(SDTMotor *x);

/** @brief Signal processing routine.
Call this function at sample rate to synthesize the engine sound.
The output is written in an array of three doubles. The first value represents
the sound picked up at the intakes, from the front of the vehicle; the second
represents the engine vibrations, mostly heard inside the cabin; the third and
last output represents the sound coming from the exhaust outlet, towards the
rear of the vehicle.
@param[out] outs Pointer to an array of three doubles, destination of the output
*/
extern void SDTMotor_dsp(SDTMotor *x, double *outs);

/** @} */

#ifdef __cplusplus
};
#endif

#endif

#line 1 "src/SDTMotor.c"


#include <math.h>
#include <stdlib.h>

/* Already included: src/SDTCommon.h */

#line 6 "src/SDTMotor.c"


/* Already included: src/SDTFilters.h */

#line 7 "src/SDTMotor.c"


/* Already included: src/SDTOscillators.h */

#line 8 "src/SDTMotor.c"


/* Already included: src/SDTStructs.h */

#line 9 "src/SDTMotor.c"


#define MAX_CYLINDERS 12
#define N_MUFFLERS 4
#define METAL_FEED 0.9
#define MUFFLER_FEED 0.5
#define JOINT_FEED 0.1
#define AIR_FEED -0.5

struct SDTMotor {
  void (*cycle)(double phase, double *pressure, double *inValve,
                double *outValve);
  SDTWaveguide *intakes[MAX_CYLINDERS], *cylinders[MAX_CYLINDERS],
      *extractors[MAX_CYLINDERS], *exhaust, *mufflers[N_MUFFLERS], *outlet;
  SDTOnePole *air, *walls;
  SDTDCFilter *intakeDC, *vibrationsDC, *outletDC;
  double rpm, throttle, phase, step, cylinderSize, compressionRatio, sparkTime,
      asymmetry, backfire, backfireRate, revIntakes, vibrations, fwdExtractors,
      revMufflers, fwdMufflers, fwdOutlet, damp, dc;
  unsigned char isRevvingDown, isBackfiring;
  int nCylinders;
};

void fourStroke(double phase, double *pressure, double *inValve,
                double *outValve) {
  double w;

  w = 2.0 * SDT_TWOPI * phase;
  *pressure = cos(w);
  *inValve = sin(w) * (phase > 0.5 && phase < 0.75);
  *outValve = -sin(w) * (phase > 0.25 && phase < 0.5);
}

void twoStroke(double phase, double *pressure, double *inValve,
               double *outValve) {
  double w;

  w = SDT_TWOPI * phase;
  *pressure = cos(w);
  *inValve = SDT_fclip(SDT_scale(*pressure, -0.33, -1, 0, 1, 1), 0, 1);
  *outValve = SDT_fclip(SDT_scale(*pressure, 0.34, -1, 0, 2, 1), 0, 1);
}

SDTMotor *SDTMotor_new(long maxDelay) {
  SDTMotor *x;
  int i;

  x = (SDTMotor *)malloc(sizeof(SDTMotor));
  x->cycle = &fourStroke;
  for (i = 0; i < MAX_CYLINDERS; i++) {
    x->intakes[i] = SDTWaveguide_new(maxDelay);
    SDTWaveguide_setRevFeedback(x->intakes[i], AIR_FEED);
    x->cylinders[i] = SDTWaveguide_new(maxDelay);
    x->extractors[i] = SDTWaveguide_new(maxDelay);
    SDTWaveguide_setFwdFeedback(x->extractors[i], JOINT_FEED);
  }
  x->exhaust = SDTWaveguide_new(maxDelay);
  SDTWaveguide_setRevFeedback(x->exhaust, JOINT_FEED);
  SDTWaveguide_setFwdFeedback(x->exhaust, MUFFLER_FEED);
  for (i = 0; i < N_MUFFLERS; i++) {
    x->mufflers[i] = SDTWaveguide_new(maxDelay);
    SDTWaveguide_setRevFeedback(x->mufflers[i], MUFFLER_FEED);
    SDTWaveguide_setFwdFeedback(x->mufflers[i], MUFFLER_FEED);
  }
  x->outlet = SDTWaveguide_new(maxDelay);
  SDTWaveguide_setRevFeedback(x->outlet, MUFFLER_FEED);
  SDTWaveguide_setFwdFeedback(x->outlet, AIR_FEED);
  x->air = SDTOnePole_new();
  x->walls = SDTOnePole_new();
  x->intakeDC = SDTDCFilter_new();
  x->vibrationsDC = SDTDCFilter_new();
  x->outletDC = SDTDCFilter_new();
  x->rpm = 700.0;
  x->throttle = 0.0;
  x->phase = 0.0;
  x->step = 120.0;
  x->cylinderSize = 500.0;
  x->compressionRatio = 10.0;
  x->sparkTime = 0.1;
  x->asymmetry = 0.1;
  x->backfire = 0.0;
  x->backfireRate = 0.0;
  x->isRevvingDown = 0;
  x->isBackfiring = 0;
  x->nCylinders = 4;
  x->damp = 20.0;
  x->dc = 20.0;
  return x;
}

void SDTMotor_setMaxDelay(SDTMotor *x, long f) {
  double intake_size = SDTMotor_getIntakeSize(x);
  double extractor_size = SDTMotor_getExtractorSize(x);
  double exhaust_size = SDTMotor_getExhaustSize(x);
  double expansion = SDTMotor_getExpansion(x);
  double muffler_size = SDTMotor_getMufflerSize(x);
  double muffler_feedback = SDTMotor_getMufflerFeedback(x);
  double outlet_size = SDTMotor_getOutletSize(x);

  for (unsigned int i = 0; i < MAX_CYLINDERS; i++) {
    SDTWaveguide_free(x->intakes[i]);
    SDTWaveguide_free(x->cylinders[i]);
    SDTWaveguide_free(x->extractors[i]);

    x->intakes[i] = SDTWaveguide_new(f);
    SDTWaveguide_setRevFeedback(x->intakes[i], AIR_FEED);
    x->cylinders[i] = SDTWaveguide_new(f);
    x->extractors[i] = SDTWaveguide_new(f);
    SDTWaveguide_setFwdFeedback(x->extractors[i], JOINT_FEED);
  }

  SDTWaveguide_free(x->exhaust);
  x->exhaust = SDTWaveguide_new(f);
  SDTWaveguide_setRevFeedback(x->exhaust, JOINT_FEED);
  SDTWaveguide_setFwdFeedback(x->exhaust, MUFFLER_FEED);

  for (unsigned int i = 0; i < N_MUFFLERS; i++) {
    SDTWaveguide_free(x->mufflers[i]);
    x->mufflers[i] = SDTWaveguide_new(f);
    SDTWaveguide_setRevFeedback(x->mufflers[i], MUFFLER_FEED);
    SDTWaveguide_setFwdFeedback(x->mufflers[i], MUFFLER_FEED);
  }

  SDTWaveguide_free(x->outlet);
  x->outlet = SDTWaveguide_new(f);
  SDTWaveguide_setRevFeedback(x->outlet, MUFFLER_FEED);
  SDTWaveguide_setFwdFeedback(x->outlet, AIR_FEED);

  SDTMotor_setIntakeSize(x, intake_size);
  SDTMotor_setExtractorSize(x, extractor_size);
  SDTMotor_setExhaustSize(x, exhaust_size);
  SDTMotor_setExpansion(x, expansion);
  SDTMotor_setMufflerSize(x, muffler_size);
  SDTMotor_setMufflerFeedback(x, muffler_feedback);
  SDTMotor_setOutletSize(x, outlet_size);
}

void SDTMotor_free(SDTMotor *x) {
  int i;

  for (i = 0; i < MAX_CYLINDERS; i++) {
    SDTWaveguide_free(x->intakes[i]);
    SDTWaveguide_free(x->cylinders[i]);
    SDTWaveguide_free(x->extractors[i]);
  }
  SDTWaveguide_free(x->exhaust);
  for (i = 0; i < N_MUFFLERS; i++) {
    SDTWaveguide_free(x->mufflers[i]);
  }
  SDTWaveguide_free(x->outlet);
  SDTOnePole_free(x->air);
  SDTOnePole_free(x->walls);
  SDTDCFilter_free(x->intakeDC);
  SDTDCFilter_free(x->vibrationsDC);
  SDTDCFilter_free(x->outletDC);
  free(x);
}

void SDTMotor_setCycle(SDTMotor *x, double f) {
  if (f == 0.0)
    SDTMotor_setFourStroke(x);
  else
    SDTMotor_setTwoStroke(x);
}

_SDT_COPY_FUNCTION(Motor)

_SDT_HASHMAP_FUNCTIONS(Motor)

json_value *SDTMotor_toJSON(const SDTMotor *x) {
  json_value *obj = json_object_new(0);

  json_object_push(obj, "maxDelay", json_integer_new(SDTMotor_getMaxDelay(x)));
  json_object_push(obj, "cycle", json_double_new(SDTMotor_getCycle(x)));
  json_object_push(obj, "nCylinders",
                   json_integer_new(SDTMotor_getNCylinders(x)));
  json_object_push(obj, "cylinderSize",
                   json_double_new(SDTMotor_getCylinderSize(x)));
  json_object_push(obj, "compressionRatio",
                   json_double_new(SDTMotor_getCompressionRatio(x)));
  json_object_push(obj, "sparkTime", json_double_new(SDTMotor_getSparkTime(x)));
  json_object_push(obj, "asymmetry", json_double_new(SDTMotor_getAsymmetry(x)));
  json_object_push(obj, "backfire", json_double_new(SDTMotor_getBackfire(x)));
  json_object_push(obj, "intakeSize",
                   json_double_new(SDTMotor_getIntakeSize(x)));
  json_object_push(obj, "extractorSize",
                   json_double_new(SDTMotor_getExtractorSize(x)));
  json_object_push(obj, "exhaustSize",
                   json_double_new(SDTMotor_getExhaustSize(x)));
  json_object_push(obj, "expansion", json_double_new(SDTMotor_getExpansion(x)));
  json_object_push(obj, "mufflerSize",
                   json_double_new(SDTMotor_getMufflerSize(x)));
  json_object_push(obj, "mufflerFeedback",
                   json_double_new(SDTMotor_getMufflerFeedback(x)));
  json_object_push(obj, "outletSize",
                   json_double_new(SDTMotor_getOutletSize(x)));
  json_object_push(obj, "throttle", json_double_new(SDTMotor_getThrottle(x)));
  json_object_push(obj, "damp", json_double_new(SDTMotor_getDamp(x)));
  json_object_push(obj, "dc", json_double_new(SDTMotor_getDc(x)));

  return obj;
}

SDTMotor *SDTMotor_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;

  unsigned int maxDelay = SDT_MOTOR_MAXDELAY_DEFAULT;
  _SDT_GET_PARAM_FROM_JSON(maxDelay, x, maxDelay, integer);

  SDTMotor *y = SDTMotor_new(maxDelay);
  return SDTMotor_setParams(y, x, 0);
}

SDTMotor *SDTMotor_setParams(SDTMotor *x, const json_value *j,
                             unsigned char unsafe) {
  if (!x || !j || j->type != json_object) return 0;

  _SDT_SET_UNSAFE_PARAM_FROM_JSON(Motor, x, j, MaxDelay, maxDelay, integer,
                                  unsafe);

  _SDT_SET_PARAM_FROM_JSON(Motor, x, j, NCylinders, nCylinders, integer);

  _SDT_SET_DOUBLE_FROM_JSON(Motor, x, j, Cycle, cycle);
  _SDT_SET_DOUBLE_FROM_JSON(Motor, x, j, CylinderSize, cylinderSize);
  _SDT_SET_DOUBLE_FROM_JSON(Motor, x, j, CompressionRatio, compressionRatio);
  _SDT_SET_DOUBLE_FROM_JSON(Motor, x, j, SparkTime, sparkTime);
  _SDT_SET_DOUBLE_FROM_JSON(Motor, x, j, Asymmetry, asymmetry)
  _SDT_SET_DOUBLE_FROM_JSON(Motor, x, j, Backfire, backfire);
  _SDT_SET_DOUBLE_FROM_JSON(Motor, x, j, IntakeSize, intakeSize);
  _SDT_SET_DOUBLE_FROM_JSON(Motor, x, j, ExtractorSize, extractorSize);
  _SDT_SET_DOUBLE_FROM_JSON(Motor, x, j, ExhaustSize, exhaustSize);
  _SDT_SET_DOUBLE_FROM_JSON(Motor, x, j, Expansion, expansion);
  _SDT_SET_DOUBLE_FROM_JSON(Motor, x, j, MufflerSize, mufflerSize);
  _SDT_SET_DOUBLE_FROM_JSON(Motor, x, j, MufflerFeedback, mufflerFeedback);
  _SDT_SET_DOUBLE_FROM_JSON(Motor, x, j, OutletSize, outletSize);
  _SDT_SET_DOUBLE_FROM_JSON(Motor, x, j, Throttle, throttle);
  _SDT_SET_DOUBLE_FROM_JSON(Motor, x, j, Damp, damp);
  _SDT_SET_DOUBLE_FROM_JSON(Motor, x, j, Dc, dc);

  return x;
}

long SDTMotor_getMaxDelay(const SDTMotor *x) {
  return SDTWaveguide_getMaxDelay(x->outlet);
}

double SDTMotor_getThrottle(const SDTMotor *x) { return x->throttle; }

double SDTMotor_getCycle(const SDTMotor *x) { return x->step == 60.0; }

int SDTMotor_getNCylinders(const SDTMotor *x) { return x->nCylinders; }

double SDTMotor_getCylinderSize(const SDTMotor *x) { return x->cylinderSize; }

double SDTMotor_getCompressionRatio(const SDTMotor *x) {
  return x->compressionRatio;
}

double SDTMotor_getSparkTime(const SDTMotor *x) { return x->sparkTime; }

double SDTMotor_getAsymmetry(const SDTMotor *x) { return x->asymmetry; }

double SDTMotor_getBackfire(const SDTMotor *x) { return x->backfire; }

double SDTMotor_getIntakeSize(const SDTMotor *x) {
  int i = 0, sign;
  sign = (i % 2) * 2 - 1;
  double coeff = sign * floor(i / 2 + 1) / MAX_CYLINDERS;
  return SDT_samplesInAir_inv(SDTWaveguide_getDelay(x->intakes[i]) /
                              (1 + coeff));
}

double SDTMotor_getExtractorSize(const SDTMotor *x) {
  int i = 0, sign;
  sign = (i % 2) * 2 - 1;
  double coeff = sign * floor(i / 2 + 1) / MAX_CYLINDERS;
  return SDT_samplesInAir_inv(SDTWaveguide_getDelay(x->extractors[i]) /
                              (1 + coeff));
}

double SDTMotor_getExhaustSize(const SDTMotor *x) {
  return SDT_samplesInAir_inv(SDTWaveguide_getDelay(x->exhaust));
}

double SDTMotor_getExpansion(const SDTMotor *x) {
  return SDTWaveguide_getRevFeedback(x->exhaust);
}

double SDTMotor_getMufflerSize(const SDTMotor *x) {
  int i = 0;
  double coeff = (0.7 + 0.6 * i / (N_MUFFLERS - 1));
  return SDT_samplesInAir_inv(SDTWaveguide_getDelay(x->mufflers[i]) / coeff);
}

double SDTMotor_getMufflerFeedback(const SDTMotor *x) {
  return SDTWaveguide_getFwdFeedback(x->exhaust);
}

double SDTMotor_getOutletSize(const SDTMotor *x) {
  return SDT_samplesInAir_inv(SDTWaveguide_getDelay(x->outlet));
}

double SDTMotor_getDamp(const SDTMotor *x) { return x->damp; }

double SDTMotor_getDc(const SDTMotor *x) { return x->dc; }

void SDTMotor_setDamp(SDTMotor *x, double f) { x->damp = f; }

void SDTMotor_setDc(SDTMotor *x, double f) { x->dc = f; }

void SDTMotor_setFilters(SDTMotor *x, double damp, double dc) {
  SDTMotor_setDamp(x, damp);
  SDTMotor_setDc(x, dc);
  SDTMotor_update(x);
}

void SDTMotor_update(SDTMotor *x) {
  SDTOnePole_lowpass(x->air, x->damp);
  SDTOnePole_lowpass(x->walls, x->damp);
  SDTDCFilter_setFrequency(x->intakeDC, x->dc);
  SDTDCFilter_setFrequency(x->vibrationsDC, x->dc);
  SDTDCFilter_setFrequency(x->outletDC, x->dc);
}

void SDTMotor_setRpm(SDTMotor *x, double f) {
  f = fmax(0.0, f);
  if ((int)f < (int)x->rpm) {
    x->isRevvingDown = 1;
  } else if ((int)f > (int)x->rpm) {
    x->backfireRate = x->backfire;
    x->isRevvingDown = 0;
  } else {
    x->isRevvingDown = 0;
  }
  x->rpm = f;
}

void SDTMotor_setThrottle(SDTMotor *x, double f) {
  x->throttle = SDT_fclip(f, 0.0, 1.0);
}

void SDTMotor_setFourStroke(SDTMotor *x) {
  x->cycle = &fourStroke;
  x->step = 120.0;
}

void SDTMotor_setTwoStroke(SDTMotor *x) {
  x->cycle = &twoStroke;
  x->step = 60.0;
}

void SDTMotor_setNCylinders(SDTMotor *x, int i) {
  x->nCylinders = SDT_clip(i, 1, MAX_CYLINDERS);
}

void SDTMotor_setCylinderSize(SDTMotor *x, double f) {
  x->cylinderSize = SDT_samplesInAir(0.01 * pow(f, 1.0 / 3.0));
}

void SDTMotor_setCompressionRatio(SDTMotor *x, double f) {
  x->compressionRatio = fmax(1.0, f);
}

void SDTMotor_setSparkTime(SDTMotor *x, double f) {
  x->sparkTime = SDT_fclip(f, SDT_MICRO, 1.0);
}

void SDTMotor_setAsymmetry(SDTMotor *x, double f) {
  x->asymmetry = SDT_fclip(f, 0.0, 1.0);
}

void SDTMotor_setBackfire(SDTMotor *x, double f) {
  x->backfire = f;  // SDT_fclip(f, 0.0, 1.0);
}

void SDTMotor_setIntakeSize(SDTMotor *x, double f) {
  double coeff;
  int i, sign;

  f = SDT_samplesInAir(f);
  for (i = 0; i < MAX_CYLINDERS; i++) {
    sign = (i % 2) * 2 - 1;
    coeff = sign * floor(i / 2 + 1) / MAX_CYLINDERS;
    SDTWaveguide_setDelay(x->intakes[i], f * (1.0 + coeff));
  }
}

void SDTMotor_setExtractorSize(SDTMotor *x, double f) {
  double coeff;
  int i, sign;

  f = SDT_samplesInAir(f);
  for (i = 0; i < MAX_CYLINDERS; i++) {
    sign = (i % 2) * 2 - 1;
    coeff = sign * floor(i / 2 + 1) / MAX_CYLINDERS;
    SDTWaveguide_setDelay(x->extractors[i], f * (1.0 + coeff));
  }
}

void SDTMotor_setExhaustSize(SDTMotor *x, double f) {
  SDTWaveguide_setDelay(x->exhaust, SDT_samplesInAir(f));
}

void SDTMotor_setExpansion(SDTMotor *x, double f) {
  int i;

  f = SDT_fclip(f, 0.0, 1.0);
  for (i = 0; i < MAX_CYLINDERS; i++) {
    SDTWaveguide_setFwdFeedback(x->extractors[i], -f);
  }
  SDTWaveguide_setRevFeedback(x->exhaust, f);
}

void SDTMotor_setMufflerSize(SDTMotor *x, double f) {
  int i;

  f = SDT_samplesInAir(f);
  for (i = 0; i < N_MUFFLERS; i++) {
    SDTWaveguide_setDelay(x->mufflers[i],
                          f * (0.7 + 0.6 * i / (N_MUFFLERS - 1)));
  }
}

void SDTMotor_setMufflerFeedback(SDTMotor *x, double f) {
  int i;

  f = SDT_fclip(f, 0.0, 1.0);
  SDTWaveguide_setFwdFeedback(x->exhaust, f);
  for (i = 0; i < N_MUFFLERS; i++) {
    SDTWaveguide_setRevFeedback(x->mufflers[i], f);
    SDTWaveguide_setFwdFeedback(x->mufflers[i], f);
  }
  SDTWaveguide_setRevFeedback(x->outlet, f);
}

void SDTMotor_setOutletSize(SDTMotor *x, double f) {
  SDTWaveguide_setDelay(x->outlet, SDT_samplesInAir(f));
}

void SDTMotor_dsp(SDTMotor *x, double *outs) {
  double position, asymmetry, phase, backfire, spark, pressure, chamber,
      inValve, outValve, inValveFeed, outValveFeed, fwdIn, revIn;
  int i;

  x->revIntakes = 0.0;
  x->vibrations = 0.0;
  x->fwdExtractors = 0.0;
  for (i = 0; i < x->nCylinders; i++) {
    position = (i + 0.5) / (double)x->nCylinders;
    asymmetry =
        0.5 * x->asymmetry * sin(SDT_TWOPI * position) / (double)x->nCylinders;
    phase = fmod(x->phase + position + asymmetry, 1.0);
    spark = sin(SDT_TWOPI * phase / x->sparkTime) * (phase < x->sparkTime) *
            x->throttle;
    x->cycle(phase, &pressure, &inValve, &outValve);
    chamber = 1.0 - (pressure * 0.5 + 0.5) * (1.0 - 1.0 / x->compressionRatio);
    inValveFeed = inValve * JOINT_FEED + (1.0 - inValve) * METAL_FEED;
    outValveFeed = outValve * JOINT_FEED + (1.0 - outValve) * METAL_FEED;
    SDTWaveguide_setDelay(x->cylinders[i], x->cylinderSize * chamber);
    SDTWaveguide_setFwdFeedback(x->intakes[i], inValveFeed);
    SDTWaveguide_setRevFeedback(x->cylinders[i], inValveFeed);
    SDTWaveguide_setFwdFeedback(x->cylinders[i], outValveFeed);
    SDTWaveguide_setRevFeedback(x->extractors[i], outValveFeed);
    // intakes
    fwdIn = inValve * SDTOnePole_dsp(x->air, SDT_whiteNoise());
    revIn = SDTWaveguide_getRevOut(x->cylinders[i]);
    SDTWaveguide_dsp(x->intakes[i], fwdIn, revIn);
    x->revIntakes += SDTWaveguide_getRevOut(x->intakes[i]);
    // cylinders
    fwdIn = spark + pressure + SDTWaveguide_getFwdOut(x->intakes[i]);
    revIn = SDTWaveguide_getRevOut(x->extractors[i]);
    SDTWaveguide_dsp(x->cylinders[i], fwdIn, revIn);
    x->vibrations += pressure + inValve + outValve + spark;
    // extractors
    fwdIn = SDTWaveguide_getFwdOut(x->cylinders[i]);
    revIn = SDTWaveguide_getRevOut(x->exhaust) / x->nCylinders;
    SDTWaveguide_dsp(x->extractors[i], fwdIn, revIn);
    x->fwdExtractors += SDTWaveguide_getFwdOut(x->extractors[i]);
  }
  x->vibrations = SDTOnePole_dsp(x->walls, x->vibrations);
  // exhaust
  fwdIn = x->fwdExtractors;
  revIn = x->revMufflers;
  SDTWaveguide_dsp(x->exhaust, fwdIn, revIn);
  // backfiring
  backfire =
      sin(SDT_TWOPI * x->phase / x->sparkTime) * (x->phase < x->sparkTime);
  x->phase = x->phase + x->rpm / x->step * SDT_timeStep;
  if (x->phase > 1.0) {
    x->isBackfiring = SDT_frand() < x->backfireRate * x->isRevvingDown;
    if (x->isBackfiring) {
      x->backfireRate *= x->backfire;
    }
  }
  x->phase = fmod(x->phase, 1.0);
  // muffler
  x->revMufflers = 0.0;
  x->fwdMufflers = 0.0;
  for (i = 0; i < N_MUFFLERS; i++) {
    fwdIn = SDTWaveguide_getFwdOut(x->exhaust) / N_MUFFLERS +
            backfire * x->isBackfiring;
    revIn = SDTWaveguide_getRevOut(x->outlet) / N_MUFFLERS;
    SDTWaveguide_dsp(x->mufflers[i], fwdIn, revIn);
    x->revMufflers += SDTWaveguide_getRevOut(x->mufflers[i]);
    x->fwdMufflers += SDTWaveguide_getFwdOut(x->mufflers[i]);
  }
  fwdIn = x->fwdMufflers;
  revIn = 0.0;
  SDTWaveguide_dsp(x->outlet, fwdIn, revIn);
  x->fwdOutlet = SDTWaveguide_getFwdOut(x->outlet);
  // remove DC offset
  outs[0] = SDTDCFilter_dsp(x->intakeDC, x->revIntakes);
  outs[1] = SDTDCFilter_dsp(x->vibrationsDC, x->vibrations);
  outs[2] = SDTDCFilter_dsp(x->outletDC, x->fwdOutlet);
}

/* Upstream source: src/SDTOscillators.c */
#line 1 "src/SDTOscillators.c"

/* Already included: src/SDTOscillators.h */

#line 1 "src/SDTOscillators.c"

#include <math.h>
#include <stdlib.h>

/* Already included: src/SDTCommon.h */

#line 4 "src/SDTOscillators.c"


#define LCG_MULT 1664525
#define LCG_ADD 1013904223

unsigned int seed = 42;

//-------------------------------------------------------------------------------------//

struct SDTPinkNoise {
  double *octaves;
  int *steps, *offsets, n, count;
};

SDTPinkNoise *SDTPinkNoise_new(int nOctaves) {
  SDTPinkNoise *x;
  int i;

  x = (SDTPinkNoise *)malloc(sizeof(SDTPinkNoise));
  x->octaves = (double *)calloc(nOctaves, sizeof(double));
  x->steps = (int *)calloc(nOctaves, sizeof(int));
  x->offsets = (int *)calloc(nOctaves, sizeof(int));
  x->n = nOctaves;
  x->count = 0;
  for (i = 0; i < x->n; i++) {
    x->steps[i] = exp2(i);
    x->offsets[i] = x->steps[i] >> 1;
  }
  return x;
}

void SDTPinkNoise_free(SDTPinkNoise *x) {
  free(x->offsets);
  free(x->steps);
  free(x->octaves);
  free(x);
}

double SDTPinkNoise_dsp(SDTPinkNoise *x) {
  double result;
  int i;

  result = 0;
  for (i = 0; i < x->n; i++) {
    if ((x->count + x->offsets[i]) % x->steps[i] == 0) {
      x->octaves[i] = SDT_whiteNoise();
    }
    result += x->octaves[i];
  }
  result /= (double)x->n;
  x->count = (x->count + 1) % x->steps[x->n - 1];
  return result;
}

//-------------------------------------------------------------------------------------//

double SDT_whiteNoise() {
  seed = seed * LCG_MULT + LCG_ADD;
  return (double)seed / (double)0x7FFFFFFF - 1.0;
}

/* Upstream source: src/SDTProjects.c */
#line 1 "src/SDTProjects.c"

/* Upstream source: src/SDTProjects.h */
#line 1 "src/SDTProjects.h"

/* Already included: src/SDTJSON.h */

#line 1 "src/SDTProjects.h"


/** @file SDTProjects.h
@defgroup sdt_projects SDTProjects.h: SDT Projects
Functions for SDT Projects
@{
*/

#ifndef SDT_PROJECTS_H
#define SDT_PROJECTS_H

/** @brief Convert to a JSON object the information about a SDT project
@param[in] argc Number of arguments
@param[in] argv Array of keys of the objects in the project
@return The project JSON object. Must be freed with json_builder_free */
extern json_value *SDTProject_toJSON(int argc, const char **argv);

/** @brief Load information about a SDT project from a JSON object
@param[in] prj The project JSON object
@param[in] unsafe If false, do not perform any memory-related changes
@return Zero on success, non-zero otherwise */
extern int SDTProject_fromJSON(const json_value *prj, unsigned char unsafe);

/** @brief Call macro for all types, except interactors
@param[in] FOO Macro */
#define _SDT_CALL_FOR_ALL_TYPES(FOO)   \
  FOO(Bouncing, bouncing, );           \
  FOO(Breaking, breaking, );           \
  FOO(Bubble, bubble, );               \
  FOO(Crumpling, crumpling, );         \
  FOO(DCMotor, dcmotor, update);       \
  FOO(Demix, demix, );                 \
  FOO(Envelope, envelope, update);     \
  FOO(Explosion, explosion, );         \
  FOO(Motor, motor, update);           \
  FOO(Myoelastic, myo, update);        \
  FOO(Pitch, pitch, );                 \
  FOO(PitchShift, pitchshift, );       \
  FOO(Resonator, resonator, update);   \
  FOO(Reverb, reverb, update);         \
  FOO(Rolling, rolling, );             \
  FOO(Scraping, scraping, );           \
  FOO(SpectralFeats, spectralfeats, ); \
  FOO(WindCavity, windcavity, );       \
  FOO(WindFlow, windflow, update);     \
  FOO(WindKarman, windkarman, );       \
  FOO(ZeroCrossing, zerox, );

#endif

/** @} */

#line 1 "src/SDTProjects.c"


/* Already included: src/SDTAnalysis.h */

#line 3 "src/SDTProjects.c"


/* Already included: src/SDTCommon.h */

#line 4 "src/SDTProjects.c"


/* Already included: src/SDTControl.h */

#line 5 "src/SDTProjects.c"


/* Already included: src/SDTDCMotor.h */

#line 6 "src/SDTProjects.c"


/* Already included: src/SDTDemix.h */

#line 7 "src/SDTProjects.c"


/* Already included: src/SDTEffects.h */

#line 8 "src/SDTProjects.c"


/* Already included: src/SDTFilters.h */

#line 9 "src/SDTProjects.c"


/* Already included: src/SDTGases.h */

#line 10 "src/SDTProjects.c"


/* Already included: src/SDTInteractors.h */

#line 11 "src/SDTProjects.c"


/* Already included: src/SDTLiquids.h */

#line 12 "src/SDTProjects.c"


/* Already included: src/SDTMotor.h */

#line 13 "src/SDTProjects.c"


/* Already included: src/SDTResonators.h */

#line 14 "src/SDTProjects.c"


/* Already included: src/SDTStructs.h */

#line 15 "src/SDTProjects.c"


/** @brief Declare JSON object
@param[in] TYPENAME SDT type
@param[in] TYPEKEY SDT JSON type key
@param[in] U Ignored */
#define _SDT_DECLARE_CASE(TYPENAME, TYPEKEY, U) \
  json_value *dict_##TYPENAME = NULL

/** @brief Push new JSON object to collector object
@param[in] TYPENAME SDT type
@param[in] TYPEKEY SDT JSON type key
@param[in] U Ignored */
#define _SDT_PUSH_CASE(TYPENAME, TYPEKEY, U)                               \
  {                                                                        \
    const SDT##TYPENAME *sdt_obj = SDT_get##TYPENAME(argv[i]);             \
    if (sdt_obj) {                                                         \
      any[i] = 1;                                                          \
      SDT_LOGA(DEBUG,                                                      \
               "While dumping project, found " #TYPEKEY " object: '%s'\n", \
               argv[i]);                                                   \
      if (!dict_##TYPENAME) {                                              \
        dict_##TYPENAME = json_object_new(0);                              \
      }                                                                    \
      json_object_push(dict_##TYPENAME, argv[i],                           \
                       SDT##TYPENAME##_toJSON(sdt_obj));                   \
    }                                                                      \
  }

/** @brief Push new JSON interactor object to collector object
@param[in] TYPENAME SDT type
@param[in] TYPEKEY SDT JSON type key
@param[in] U Ignored */
#define _SDT_INTERACTOR_PUSH_CASE(TYPENAME, TYPEKEY, U) \
  if (SDTInteractor_is##TYPENAME(sdt_obj)) {            \
    any[i] = any[j] = 1;                                \
    SDT_LOGA(DEBUG,                                     \
             "While loading project, found " #TYPEKEY   \
             " interactor involving '%s' and '%s'\n",   \
             argv[i], argv[j]);                         \
    if (!arr_##TYPENAME) {                              \
      arr_##TYPENAME = json_array_new(0);               \
    }                                                   \
    json_array_push(arr_##TYPENAME, sdt_jobj);          \
  }

/** @brief Push non-empty collector objects to project JSON object
@param[in] TYPENAME SDT type
@param[in] TYPEKEY SDT JSON type key
@param[in] U Ignored  */
#define _SDT_COLLECT_CASE(TYPENAME, TYPEKEY, U)       \
  if (dict_##TYPENAME) {                              \
    json_object_push(prj, #TYPEKEY, dict_##TYPENAME); \
  }

/** @brief Push non-empty collector arrays to interactors JSON object
@param[in] TYPENAME SDT type
@param[in] TYPEKEY SDT JSON type key
@param[in] U Ignored  */
#define _SDT_INTERACTOR_COLLECT_CASE(TYPENAME, TYPEKEY, U)       \
  if (arr_##TYPENAME) {                                          \
    if (!dict_Interactor) {                                      \
      dict_Interactor = json_object_new(0);                      \
    }                                                            \
    json_object_push(dict_Interactor, #TYPEKEY, arr_##TYPENAME); \
  }

json_value *SDTProject_toJSON(int argc, const char **argv) {
  json_value *prj = json_object_new(0);
  _SDT_CALL_FOR_ALL_TYPES(_SDT_DECLARE_CASE);
  json_value *arr_Impact = NULL;
  json_value *arr_Friction = NULL;
  json_value *dict_Interactor = NULL;

  unsigned char *any = (unsigned char *)calloc(argc, sizeof(unsigned char));
  for (int i = 0; i < argc; ++i) {
    _SDT_CALL_FOR_ALL_TYPES(_SDT_PUSH_CASE);
    // Check pairs of keys for interactors
    for (int j = 0; j < argc; ++j) {
      if (i == j) continue;
      const SDTInteractor *sdt_obj = SDT_getInteractor(argv[i], argv[j]);
      if (sdt_obj) {
        json_value *sdt_jobj = SDTInteractor_toJSON(sdt_obj);
        // Add resonator keys
        json_object_push(sdt_jobj, "resonator0", json_string_new(argv[i]));
        json_object_push(sdt_jobj, "resonator1", json_string_new(argv[j]));
        // Push to correct array
        _SDT_INTERACTOR_PUSH_CASE(Impact, impact, )
        else _SDT_INTERACTOR_PUSH_CASE(Friction, friction, ) else {
          json_builder_free(sdt_jobj);
        }
      }
    }
  }
  for (int i = 0; i < argc; ++i) {
    if (!any[i]) {
      SDT_LOGA(
          WARN,
          "While dumping project, couldn't find any object for key: '%s'\n",
          argv[i]);
    }
  }
  free(any);

  // Push collectors objects/arrays to project object
  // project
  //  |
  //  +- bouncing
  //  |   + <bouncing objects>
  //  +- ...
  //  |
  //  +- zerox
  //  |   + <zerox objects>
  //  +- interactor
  //      + impact
  //      |  + <impact objects>
  //      + friction
  //         + <friction objects>
  _SDT_CALL_FOR_ALL_TYPES(_SDT_COLLECT_CASE);
  _SDT_INTERACTOR_COLLECT_CASE(Impact, impact, );
  _SDT_INTERACTOR_COLLECT_CASE(Friction, friction, );
  _SDT_COLLECT_CASE(Interactor, interactor, );
  return prj;
}

/** @brief Pull non-empty collector objects from project JSON object
@param[in] TYPENAME SDT type
@param[in] TYPEKEY SDT JSON type key
@param[in] U Type `update` to trigger the structure update function  */
#define _SDT_PULL_CASE(TYPENAME, TYPEKEY, U)                                   \
  {                                                                            \
    const json_value *d = SDTJSON_object_get_by_key(prj, #TYPEKEY);            \
    if (d && d->type == json_object) {                                         \
      for (unsigned int i = 0; i < d->u.object.length; ++i) {                  \
        SDT##TYPENAME *sdt_obj =                                               \
            SDT_get##TYPENAME(d->u.object.values[i].name);                     \
        if (sdt_obj) {                                                         \
          SDT_LOGA(DEBUG,                                                      \
                   "While loading project, found " #TYPEKEY " object: '%s'\n", \
                   d->u.object.values[i].name);                                \
          SDT##TYPENAME##_setParams(sdt_obj, d->u.object.values[i].value,      \
                                    unsafe);                                   \
          _SDT_TYPE_UPDATE_##U(TYPENAME, sdt_obj);                             \
        } else {                                                               \
          SDT_LOGA(WARN,                                                       \
                   "While loading project, couldn't find " #TYPEKEY            \
                   " object: '%s'\n",                                          \
                   d->u.object.values[i].name);                                \
        }                                                                      \
      }                                                                        \
    }                                                                          \
  }

/** @brief Pull non-empty collector objects from project JSON object for
interactors
@param[in] TYPENAME SDT type
@param[in] TYPEKEY SDT JSON type key
@param[in] U Type `update` to trigger the structure update function */
#define _SDT_INTERACTOR_PULL_CASE(TYPENAME, TYPEKEY, U)                        \
  {                                                                            \
    const json_value *d = SDTJSON_object_get_by_key(prj, "interactor");        \
    if (d && d->type == json_object) {                                         \
      const json_value *a = SDTJSON_object_get_by_key(d, #TYPEKEY);            \
      if (a && a->type == json_array) {                                        \
        for (unsigned int i = 0; i < a->u.array.length; ++i) {                 \
          if (a->u.array.values[i]->type == json_object) {                     \
            const json_value *k0, *k1;                                         \
            k0 =                                                               \
                SDTJSON_object_get_by_key(a->u.array.values[i], "resonator0"); \
            if (k0 && k0->type == json_string) {                               \
              k1 = SDTJSON_object_get_by_key(a->u.array.values[i],             \
                                             "resonator1");                    \
              if (k1 && k1->type == json_string) {                             \
                SDTInteractor *sdt_obj =                                       \
                    SDT_getInteractor(k0->u.string.ptr, k1->u.string.ptr);     \
                if (sdt_obj && SDTInteractor_is##TYPENAME(sdt_obj)) {          \
                  SDT_LOGA(DEBUG,                                              \
                           "While loading project, found " #TYPEKEY            \
                           " object involving '%s' and '%s'\n",                \
                           k0->u.string.ptr, k1->u.string.ptr);                \
                  SDTInteractor_setParams(sdt_obj, a->u.array.values[i],       \
                                          unsafe);                             \
                  _SDT_TYPE_UPDATE_##U(Interactor, sdt_obj);                   \
                } else {                                                       \
                  SDT_LOGA(WARN,                                               \
                           "While loading project, couldn't find " #TYPEKEY    \
                           " object involving '%s' and '%s'\n",                \
                           k0->u.string.ptr, k1->u.string.ptr);                \
                }                                                              \
              } else {                                                         \
                SDT_LOG(WARN, "Found " #TYPEKEY                                \
                              " in project where \"resonator1\" is missing "   \
                              "or not a string\n");                            \
                r = 3;                                                         \
              }                                                                \
            } else {                                                           \
              SDT_LOG(WARN, "Found " #TYPEKEY                                  \
                            " in project where \"resonator0\" is missing or "  \
                            "not a string\n");                                 \
              r = 2;                                                           \
            }                                                                  \
          }                                                                    \
        }                                                                      \
      }                                                                        \
    }                                                                          \
  }

int SDTProject_fromJSON(const json_value *prj, unsigned char unsafe) {
  if (!prj || prj->type != json_object) return 1;
  int r = 0;
  _SDT_CALL_FOR_ALL_TYPES(_SDT_PULL_CASE);
  _SDT_INTERACTOR_PULL_CASE(Impact, impact, );
  _SDT_INTERACTOR_PULL_CASE(Friction, friction, );
  return r;
}

/* Upstream source: src/SDTResonators.c */
#line 1 "src/SDTResonators.c"

/* Already included: src/SDTResonators.h */

#line 1 "src/SDTResonators.c"


#include <math.h>
#include <stdlib.h>
#include <string.h>

/* Already included: src/SDTCommon.h */

#line 7 "src/SDTResonators.c"


/* Already included: src/SDTInteractors.h */

#line 8 "src/SDTResonators.c"


/* Already included: src/SDTStructs.h */

#line 9 "src/SDTResonators.c"


#define MAX_POS 10000.0

struct SDTResonator {
  double fragmentSize, *freqs, *decays, *weights, **gains, *m, *k, *b1, *a1,
      *a2, *b0v, *b1v, *p0, *p1, *v, *f;
  int nModes, nPickups, activeModes;
};

static double modalPosition(const SDTResonator *x, unsigned int mode,
                            double f) {
  return SDT_fclip(
      x->b1[mode] * f - x->a1[mode] * x->p0[mode] - x->a2[mode] * x->p1[mode],
      -MAX_POS, MAX_POS);
}

static double modalVelocity(const SDTResonator *x, unsigned int mode,
                            double p) {
  return x->b0v[mode] * p + x->b1v[mode] * x->p0[mode];
}

static double modalEnergy(const SDTResonator *x, unsigned int mode, double p,
                          double v) {
  return 0.5 * (x->k[mode] * p * p + x->m[mode] * v * v);
}

static void distributeForce(const SDTResonator *x, unsigned int pickup,
                            double *fs, double f) {
  int mode;

  for (mode = 0; mode < x->activeModes; mode++) {
    fs[mode] = x->gains[pickup][x->nModes] > 0.0
                   ? f * x->gains[pickup][mode] / x->gains[pickup][x->nModes]
                   : f / x->activeModes;
  }
}

static void updateState(SDTResonator *x, unsigned int mode) {
  x->p1[mode] = (x->v[mode] - x->b0v[mode] * x->p0[mode]) / x->b1v[mode];
}

static void updateMode(SDTResonator *x, unsigned int mode) {
  double u, w, wt, m, k, d, g, r, coswt, sincwt, tsincwt;

  u = sqrt(x->fragmentSize);
  w = SDT_TWOPI * x->freqs[mode];
  wt = w * SDT_timeStep / u;
  m = x->weights[mode] * x->fragmentSize;
  k = w * w * x->weights[mode];
  if (wt < acos(-0.9995) && m > SDT_MICRO) {
    d = x->decays[mode] * u;
    g = d > 0.0 ? 2.0 / d : 0.0;
    r = exp(-g * SDT_timeStep);
    coswt = cos(wt);
    sincwt = wt > 0.0 ? sin(wt) / wt : 1.0;
    tsincwt = sincwt * SDT_timeStep;
    x->b1[mode] = r * sincwt * SDT_timeStep * SDT_timeStep / m;
    x->a1[mode] = -2.0 * r * coswt;
    x->a2[mode] = r * r;
    x->b0v[mode] = coswt / tsincwt - g;
    x->b1v[mode] = -r / tsincwt;
    x->v[mode] *= sqrt(x->m[mode] / m);
    x->p0[mode] *= k > 0.0 ? sqrt(x->k[mode] / k) : 1.0;
    updateState(x, mode);
    x->m[mode] = m;
    x->k[mode] = k;
  } else {
    x->m[mode] = 0.0;
    x->k[mode] = 0.0;
    x->b1[mode] = 0.0;
    x->a1[mode] = 0.0;
    x->a2[mode] = 0.0;
    x->b0v[mode] = 0.0;
    x->b1v[mode] = 0.0;
  }
}

static void updatePickup(SDTResonator *x, unsigned int pickup) {
  int mode;

  x->gains[pickup][x->nModes] = 0.0;
  for (mode = 0; mode < x->activeModes; mode++) {
    x->gains[pickup][x->nModes] += x->gains[pickup][mode];
  }
}

static void updateModes(SDTResonator *x) {
  int mode;

  for (mode = 0; mode < x->activeModes; mode++) {
    updateMode(x, mode);
  }
}

static void updatePickups(SDTResonator *x) {
  int pickup;

  for (pickup = 0; pickup < x->nPickups; pickup++) {
    updatePickup(x, pickup);
  }
}

void SDTResonator_update(SDTResonator *x) {
  updateModes(x);
  updatePickups(x);
}

SDTResonator *SDTResonator_new(unsigned int nModes, unsigned int nPickups) {
  SDTResonator *x;
  int pickup, mode;

  x = (SDTResonator *)malloc(sizeof(SDTResonator));
  x->freqs = (double *)malloc(nModes * sizeof(double));
  x->decays = (double *)malloc(nModes * sizeof(double));
  x->weights = (double *)malloc(nModes * sizeof(double));
  x->gains = (double **)malloc(nPickups * sizeof(double *));
  for (pickup = 0; pickup < nPickups; pickup++) {
    x->gains[pickup] = (double *)malloc((nModes + 1) * sizeof(double));
  }
  x->m = (double *)malloc(nModes * sizeof(double));
  x->k = (double *)malloc(nModes * sizeof(double));
  x->b1 = (double *)malloc(nModes * sizeof(double));
  x->a1 = (double *)malloc(nModes * sizeof(double));
  x->a2 = (double *)malloc(nModes * sizeof(double));
  x->b0v = (double *)malloc(nModes * sizeof(double));
  x->b1v = (double *)malloc(nModes * sizeof(double));
  x->p0 = (double *)malloc(nModes * sizeof(double));
  x->p1 = (double *)malloc(nModes * sizeof(double));
  x->v = (double *)malloc(nModes * sizeof(double));
  x->f = (double *)malloc(nModes * sizeof(double));
  x->fragmentSize = 0.0;
  for (mode = 0; mode < nModes; mode++) {
    x->freqs[mode] = 0.0;
    x->decays[mode] = 0.0;
    x->weights[mode] = 0.0;
    x->m[mode] = 0.0;
    x->k[mode] = 0.0;
    x->b1[mode] = 0.0;
    x->a1[mode] = 0.0;
    x->a2[mode] = 0.0;
    x->b0v[mode] = 0.0;
    x->b1v[mode] = 0.0;
    x->p0[mode] = 0.0;
    x->p1[mode] = 0.0;
    x->v[mode] = 0.0;
    x->f[mode] = 0.0;
  }
  for (pickup = 0; pickup < nPickups; pickup++) {
    for (mode = 0; mode <= nModes; mode++) {
      x->gains[pickup][mode] = 0.0;
    }
  }
  x->nModes = nModes;
  x->nPickups = nPickups;
  x->activeModes = 0;
  return x;
}

void SDTResonator_free(SDTResonator *x) {
  int pickup;

  free(x->freqs);
  free(x->decays);
  free(x->weights);
  for (pickup = 0; pickup < x->nPickups; pickup++) {
    free(x->gains[pickup]);
  }
  free(x->gains);
  free(x->m);
  free(x->k);
  free(x->b1);
  free(x->a1);
  free(x->a2);
  free(x->b0v);
  free(x->b1v);
  free(x->p0);
  free(x->p1);
  free(x->v);
  free(x->f);
  free(x);
}

void SDTResonator_setNPickups(SDTResonator *x, int f) {
  if (f == x->nPickups) return;

  if (f > x->nPickups) {
    double **new_gains = (double **)malloc(f * sizeof(double *));
    int pickup = 0;
    // Copy over first old arrays
    for (; pickup < x->nPickups; pickup++) {
      new_gains[pickup] = x->gains[pickup];
    }
    free(x->gains);
    x->gains = new_gains;
    // Allocate and clear new arrays
    for (; pickup < f; pickup++) {
      new_gains[pickup] = (double *)malloc((x->nModes + 1) * sizeof(double));
      for (int mode = 0; mode <= x->nModes; mode++) {
        new_gains[pickup][mode] = 0.0;
      }
    }
  } else {
    // Deallocate last old arrays
    for (int pickup = f; pickup < x->nPickups; pickup++) {
      free(x->gains[pickup]);
    }
  }

  x->nPickups = f;
  SDTResonator_update(x);
}

#define _SDTResonator_setNModes_loopHelp(X)         \
  __new_mem = (double *)malloc(f * sizeof(double)); \
  for (mode = 0; mode < x->nModes; mode++) {        \
    __new_mem[mode] = x->X[mode];                   \
  }                                                 \
  for (; mode < f; mode++) {                        \
    __new_mem[mode] = 0.0;                          \
  }                                                 \
  free(x->X);                                       \
  x->X = __new_mem;

void SDTResonator_setNModes(SDTResonator *x, int f) {
  if (f == x->nModes) return;

  if (f > x->nModes) {
    double *__new_mem;
    int mode;
    _SDTResonator_setNModes_loopHelp(freqs);
    _SDTResonator_setNModes_loopHelp(decays);
    _SDTResonator_setNModes_loopHelp(weights);
    _SDTResonator_setNModes_loopHelp(m);
    _SDTResonator_setNModes_loopHelp(k);
    _SDTResonator_setNModes_loopHelp(b1);
    _SDTResonator_setNModes_loopHelp(a1);
    _SDTResonator_setNModes_loopHelp(a2);
    _SDTResonator_setNModes_loopHelp(b0v);
    _SDTResonator_setNModes_loopHelp(b1v);
    _SDTResonator_setNModes_loopHelp(p0);
    _SDTResonator_setNModes_loopHelp(p1);
    _SDTResonator_setNModes_loopHelp(v);
    _SDTResonator_setNModes_loopHelp(f);
    for (int pickup = 0; pickup < x->nPickups; pickup++) {
      _SDTResonator_setNModes_loopHelp(gains[pickup]);
    }
  }  // Else, just update nModes, no deallocation needed

  x->nModes = f;
  SDTResonator_update(x);
}

_SDT_COPY_FUNCTION(Resonator)

static SDTHashmap *hashmap_Resonator = NULL;

int SDT_registerResonator(SDTResonator *x, const char *key) {
  if (!hashmap_Resonator) hashmap_Resonator = SDTHashmap_new(59);
  if (SDTHashmap_put(hashmap_Resonator, key, x)) {
    SDT_LOGA(WARN, "Not registering. Key already present: %s\n", key);
    return 1;
  }
  SDT_updateInteractors(key);
  return 0;
}

SDTResonator *SDT_getResonator(const char *key) {
  return (hashmap_Resonator) ? SDTHashmap_get(hashmap_Resonator, key) : 0;
}

int SDT_unregisterResonator(const char *key) {
  if (!hashmap_Resonator) return 1;
  if (SDTHashmap_del(hashmap_Resonator, key)) return 1;
  if (SDTHashmap_empty(hashmap_Resonator)) {
    SDT_LOGA(DEBUG, "Deleting hashmap (was emptied): %p\n", hashmap_Resonator);
    SDTHashmap_free(hashmap_Resonator);
    hashmap_Resonator = NULL;
  }
  SDT_updateInteractors(key);
  return 0;
}

double SDTResonator_getPosition(const SDTResonator *x, unsigned int pickup) {
  double out;
  int mode;

  out = 0.0;
  if (pickup < x->nPickups) {
    for (mode = 0; mode < x->activeModes; mode++) {
      out += x->p0[mode] * x->gains[pickup][mode];
    }
  }
  return out;
}

double SDTResonator_getVelocity(const SDTResonator *x, unsigned int pickup) {
  double out;
  int mode;

  out = 0.0;
  if (pickup < x->nPickups) {
    for (mode = 0; mode < x->activeModes; mode++) {
      out += x->v[mode] * x->gains[pickup][mode];
    }
  }
  return out;
}

double SDTResonator_getFrequency(const SDTResonator *x, unsigned int mode) {
  return (mode < x->nModes) ? x->freqs[mode] : 0.0;
}

double SDTResonator_getDecay(const SDTResonator *x, unsigned int mode) {
  return (mode < x->nModes) ? x->decays[mode] : 0.0;
}

double SDTResonator_getWeight(const SDTResonator *x, unsigned int mode) {
  return (mode < x->nModes) ? x->weights[mode] : 0.0;
}

double SDTResonator_getGain(const SDTResonator *x, unsigned int pickup,
                            unsigned int mode) {
  return ((mode < x->nModes) && (pickup < x->nPickups)) ? x->gains[pickup][mode]
                                                        : 0.0;
}

int SDTResonator_getNPickups(const SDTResonator *x) { return x->nPickups; }

int SDTResonator_getNModes(const SDTResonator *x) { return x->nModes; }

int SDTResonator_getActiveModes(const SDTResonator *x) {
  return x->activeModes;
}

double SDTResonator_getFragmentSize(const SDTResonator *x) {
  return x->fragmentSize;
}

void SDTResonator_setPosition(SDTResonator *x, unsigned int pickup, double f) {
  int mode;

  if (pickup < x->nPickups && x->gains[pickup][x->nModes] > 0.0) {
    for (mode = 0; mode < x->activeModes; mode++) {
      x->p0[mode] = f / x->gains[pickup][x->nModes];
      updateState(x, mode);
    }
  }
}

void SDTResonator_setVelocity(SDTResonator *x, unsigned int pickup, double f) {
  int mode;

  if (pickup < x->nPickups && x->gains[pickup][x->nModes] > 0.0) {
    for (mode = 0; mode < x->activeModes; mode++) {
      x->v[mode] = f / x->gains[pickup][x->nModes];
      updateState(x, mode);
    }
  }
}

void SDTResonator_setFrequency(SDTResonator *x, unsigned int mode, double f) {
  if (mode < x->nModes) {
    x->freqs[mode] = f;
    updateMode(x, mode);
  }
}

void SDTResonator_setDecay(SDTResonator *x, unsigned int mode, double f) {
  if (mode < x->nModes) {
    x->decays[mode] = fmax(0.0, f);
    updateMode(x, mode);
  }
}

void SDTResonator_setWeight(SDTResonator *x, unsigned int mode, double f) {
  if (mode < x->nModes) {
    x->weights[mode] = fmax(0.0, f);
    updateMode(x, mode);
  }
}

void SDTResonator_setGain(SDTResonator *x, unsigned int pickup,
                          unsigned int mode, double f) {
  if (mode < x->nModes && pickup < x->nPickups) {
    x->gains[pickup][mode] = fmax(f, 0.0);
    updatePickup(x, pickup);
  }
}

void SDTResonator_setFragmentSize(SDTResonator *x, double f) {
  x->fragmentSize = SDT_fclip(f, 0.0, 1.0);
  updateModes(x);
}

void SDTResonator_setActiveModes(SDTResonator *x, unsigned int i) {
  x->activeModes = SDT_clip(i, 0, x->nModes);
  SDTResonator_update(x);
}

void SDTResonator_applyForce(SDTResonator *x, unsigned int pickup, double f) {
  double fs[x->activeModes];
  int mode;

  if (pickup < x->nPickups) {
    if (!isnormal(f)) f = 0.0;
    distributeForce(x, pickup, fs, f);
    for (mode = 0; mode < x->activeModes; mode++) {
      x->f[mode] += fs[mode];
    }
  }
}

double SDTResonator_computeEnergy(SDTResonator *x, unsigned int pickup,
                                  double f) {
  double out, fs[x->activeModes], p, v;
  int mode;

  out = 0.0;
  if (pickup < x->nPickups) {
    if (!isnormal(f)) f = 0.0;
    distributeForce(x, pickup, fs, f);
    for (mode = 0; mode < x->activeModes; mode++) {
      p = modalPosition(x, mode, x->f[mode] + fs[mode]);
      v = modalVelocity(x, mode, p);
      out += modalEnergy(x, mode, p, v) * x->gains[pickup][mode];
    }
  }
  return out;
}

void SDTResonator_dsp(SDTResonator *x) {
  double p;
  int mode;

  for (mode = 0; mode < x->activeModes; mode++) {
    p = modalPosition(x, mode, x->f[mode]);
    x->v[mode] = modalVelocity(x, mode, p);
    x->p1[mode] = x->p0[mode];
    x->p0[mode] = p;
    x->f[mode] = 0.0;
  }
}

//-------------------------------------------------------------------------------------//

#define _SDTResonator_toArrayJSON(ATTR)                                  \
  json_value *_SDTResonator_to##ATTR##JSON(const SDTResonator *x) {      \
    json_value *a = json_array_new(0);                                   \
    const int n_modes = SDTResonator_getNModes(x);                       \
    for (int n = 0; n < n_modes; ++n) {                                  \
      json_array_push(a, json_double_new(SDTResonator_get##ATTR(x, n))); \
    }                                                                    \
    return a;                                                            \
  }

_SDTResonator_toArrayJSON(Frequency);
_SDTResonator_toArrayJSON(Decay);
_SDTResonator_toArrayJSON(Weight);

json_value *_SDTResonator_toGainJSON(const SDTResonator *x) {
  json_value *a = json_array_new(0), *ap;
  const int n_modes = SDTResonator_getNModes(x);
  const int n_pups = SDTResonator_getNPickups(x);
  int n, p;
  for (p = 0; p < n_pups; ++p) {
    ap = json_array_new(0);
    for (n = 0; n < n_modes; ++n) {
      json_array_push(ap, json_double_new(SDTResonator_getGain(x, p, n)));
    }
    json_array_push(a, ap);
  }
  return a;
}

json_value *SDTResonator_toJSON(const SDTResonator *x) {
  json_value *obj = json_object_new(0);

  // Array members
  json_object_push(obj, "freqs", _SDTResonator_toFrequencyJSON(x));
  json_object_push(obj, "decays", _SDTResonator_toDecayJSON(x));
  json_object_push(obj, "weights", _SDTResonator_toWeightJSON(x));

  // Array of arrays
  json_object_push(obj, "gains", _SDTResonator_toGainJSON(x));

  // Scalar members
  json_object_push(obj, "nModes", json_integer_new(SDTResonator_getNModes(x)));
  json_object_push(obj, "nPickups",
                   json_integer_new(SDTResonator_getNPickups(x)));
  json_object_push(obj, "activeModes",
                   json_integer_new(SDTResonator_getActiveModes(x)));
  json_object_push(obj, "fragmentSize",
                   json_double_new(SDTResonator_getFragmentSize(x)));
  return obj;
}

SDTResonator *SDTResonator_fromJSON(const json_value *x) {
  if (!x || x->type != json_object) return 0;

  int nModes = SDT_RESONATOR_NMODES_DEFAULT;
  int nPickups = SDT_RESONATOR_NPICKUPS_DEFAULT;
  _SDT_GET_PARAM_FROM_JSON(nModes, x, nModes, integer);
  _SDT_GET_PARAM_FROM_JSON(nPickups, x, nPickups, integer);

  SDTResonator *y = SDTResonator_new(nModes, nPickups);
  return SDTResonator_setParams(y, x, 0);
}

SDTResonator *SDTResonator_setParams(SDTResonator *x, const json_value *j,
                                     unsigned char unsafe) {
  // Set n modes/pickups (unsafe)
  _SDT_SET_UNSAFE_PARAM_FROM_JSON(Resonator, x, j, NModes, nModes, integer,
                                  unsafe);
  _SDT_SET_UNSAFE_PARAM_FROM_JSON(Resonator, x, j, NPickups, nPickups, integer,
                                  unsafe);
  // Scalar members
  _SDT_SET_PARAM_FROM_JSON(Resonator, x, j, ActiveModes, activeModes, integer);
  _SDT_SET_DOUBLE_FROM_JSON(Resonator, x, j, FragmentSize, fragmentSize);

  // Array members
  unsigned int mode, pickup;
  const json_value *v_f = SDTJSON_object_get_by_key(j, "freqs");
  const json_value *v_d = SDTJSON_object_get_by_key(j, "decays");
  const json_value *v_w = SDTJSON_object_get_by_key(j, "weights");
  for (mode = 0; mode < x->nModes; ++mode) {
    SDTResonator_setFrequency(
        x, mode,
        SDTJSON_array_get_number(v_f, mode,
                                 SDTResonator_getFrequency(x, mode)));
    SDTResonator_setDecay(
        x, mode,
        SDTJSON_array_get_number(v_d, mode, SDTResonator_getDecay(x, mode)));
    SDTResonator_setWeight(
        x, mode,
        SDTJSON_array_get_number(v_w, mode, SDTResonator_getWeight(x, mode)));
  }

  // Array of arrays
  const json_value *v_g = SDTJSON_object_get_by_key(j, "gains");
  if (v_g && v_g->type == json_array) {
    for (pickup = 0; pickup < x->nPickups; ++pickup) {
      for (mode = 0; mode < x->nModes; ++mode) {
        SDTResonator_setGain(
            x, pickup, mode,
            SDTJSON_array_get_number(v_g->u.array.values[pickup], mode,
                                     SDTResonator_getGain(x, pickup, mode)));
      }
    }
  }

  SDTResonator_update(x);
  return x;
}

/* Upstream source: src/SDTStructs.c */
#line 1 "src/SDTStructs.c"

/* Already included: src/SDTStructs.h */

#line 1 "src/SDTStructs.c"


#include <math.h>
#include <stdlib.h>
#include <string.h>

/* Already included: src/SDTCommon.h */

#line 7 "src/SDTStructs.c"


typedef struct SDTHashItem {
  char *key;
  void *value;
  struct SDTHashItem *next;
} SDTHashItem;

struct SDTHashmap {
  SDTHashItem **bins, *item, *prev;
  int size;
};

int SDTHashmap_hash(SDTHashmap *x, const char *key) {
  int h = 0;
  for (const char *c = key; *c; c++) h = (h * 31 + *c) % x->size;
  return h;
}

int SDTHashmap_lookup(SDTHashmap *x, const char *key) {
  int hash;

  hash = SDTHashmap_hash(x, key);
  x->prev = NULL;
  x->item = x->bins[hash];
  while (x->item) {
    if (!strcmp(x->item->key, key)) break;
    x->prev = x->item;
    x->item = x->item->next;
  }
  return hash;
}

SDTHashmap *SDTHashmap_new(int size) {
  SDTHashmap *x;
  int i;

  x = (SDTHashmap *)malloc(sizeof(SDTHashmap));
  x->bins = (SDTHashItem **)malloc(size * sizeof(SDTHashItem *));
  for (i = 0; i < size; i++) {
    x->bins[i] = NULL;
  }
  x->size = size;
  return x;
}

void SDTHashmap_free(SDTHashmap *x) {
  SDTHashmap_clear(x);
  free(x->bins);
  free(x);
}

void *SDTHashmap_get(SDTHashmap *x, const char *key) {
  SDTHashmap_lookup(x, key);
  return x->item ? x->item->value : NULL;
}

int SDTHashmap_put(SDTHashmap *x, const char *key, void *value) {
  int hash;

  hash = SDTHashmap_lookup(x, key);
  if (x->item) return 1;
  x->item = (SDTHashItem *)malloc(sizeof(SDTHashItem));
  x->item->key = (char *)malloc(strlen(key) + 1);
  strcpy(x->item->key, key);
  x->item->value = value;
  x->item->next = x->bins[hash];
  x->bins[hash] = x->item;
  return 0;
}

int SDTHashmap_del(SDTHashmap *x, const char *key) {
  int hash;

  hash = SDTHashmap_lookup(x, key);
  if (!x->item) return 1;
  if (x->prev)
    x->prev->next = x->item->next;
  else
    x->bins[hash] = x->item->next;
  free(x->item->key);
  free(x->item);
  return 0;
}

void SDTHashmap_clear(SDTHashmap *x) {
  SDTHashItem *item, *next;

  for (int i = 0; i < x->size; i++) {
    item = x->bins[i];
    while (item) {
      next = item->next;
      free(item->key);
      free(item);
      item = next;
    }
    x->bins[i] = NULL;
  }
}

int SDTHashmap_empty(const SDTHashmap *x) {
  for (int i = 0; i < x->size; i++)
    if (x->bins[i]) return 0;
  return 1;
}
