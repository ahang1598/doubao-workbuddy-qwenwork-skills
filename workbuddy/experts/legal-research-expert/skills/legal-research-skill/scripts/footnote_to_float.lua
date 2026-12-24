-- Convert Pandoc Note blocks into valid inline content for WeasyPrint's
-- float: footnote implementation. Links remain live in the generated PDF.
--
-- Contract: one footnote holds exactly one statute (一脚注一法条). Each
-- footnote definition is a single paragraph, so its body flattens to a flat
-- inline run. Paragraph breaks inside a note (should not normally occur) are
-- joined with a soft LineBreak to stay valid inside a `float: footnote` span.

local function extend(target, values)
  for _, value in ipairs(values) do
    table.insert(target, value)
  end
end

local function blocks_to_inlines(blocks)
  local result = {}
  for index, block in ipairs(blocks) do
    if block.t == 'Para' or block.t == 'Plain' then
      extend(result, block.content)
    else
      local text = pandoc.utils.stringify(block)
      if text ~= '' then
        table.insert(result, pandoc.Str(text))
      end
    end
    if index < #blocks then
      table.insert(result, pandoc.LineBreak())
    end
  end
  return result
end

function Note(note)
  return pandoc.Span(
    blocks_to_inlines(note.content),
    pandoc.Attr('', {'footnote'})
  )
end
