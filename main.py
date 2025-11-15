import os
import requests
import json
import math

# --- Helper Functions ---

def _figma_color_to_css(figma_color):
    """
    Converts a Figma color object (0-1 scale) to an RGBA CSS string.
    """
    if not figma_color:
        return "transparent"
    
    r = int(figma_color.get('r', 0) * 255)
    g = int(figma_color.get('g', 0) * 255)
    b = int(figma_color.get('b', 0) * 255)
    a = figma_color.get('a', 1)
    
    return f"rgba({r}, {g}, {b}, {a})"

def _find_node_by_name(node, name):
    """
    Recursively searches the node tree for a node with a specific name.
    """
    if node.get('name') == name:
        return node
    
    if 'children' in node:
        for child in node['children']:
            found = _find_node_by_name(child, name)
            if found:
                return found
    return None

def _map_figma_alignment_to_css(figma_align):
    """
    Maps Figma's alignment strings to CSS flexbox properties.
    """
    mapping = {
        'MIN': 'flex-start',
        'CENTER': 'center',
        'MAX': 'flex-end',
        'SPACE_BETWEEN': 'space-between'
    }
    return mapping.get(figma_align, 'flex-start') # Default to flex-start

class FigmaConverter:
    """
    Converts a Figma file's frame into a single HTML/CSS file.
    """
    def __init__(self, file_key, token):
        self.file_key = file_key
        self.api_token = token
        self.api_url = f"https://api.figma.com/v1/files/{self.file_key}"
        self.figma_json = None
        self.css_rules = []
        self.global_css = [] # For body and html styles

    def fetch_file(self):
        """
        Fetches the complete file JSON from the Figma API.
        """
        print("Fetching Figma file...")
        headers = {'X-Figma-Token': self.api_token}
        try:
            response = requests.get(self.api_url, headers=headers)
            response.raise_for_status() # Raises an error for bad responses
            self.figma_json = response.json()
            print("Successfully fetched file.")
        except requests.exceptions.RequestException as e:
            print(f"Error fetching Figma file: {e}")
            self.figma_json = None

    def _parse_fills(self, fills):
        """
        Parses the fill array (backgrounds, gradients, etc.).
        Returns a list of CSS style strings.
        """
        if not fills: 
            return []
        
        visible_fills = [f for f in fills if f.get('visible', True) and f.get('opacity', 1) > 0]
        if not visible_fills:
            return []

        fill = visible_fills[0] 
        
        if fill['type'] == 'SOLID':
            return [f"background-color: {_figma_color_to_css(fill['color'])};"]
        
        if fill['type'] == 'GRADIENT_LINEAR':
            handles = fill['gradientHandlePositions']
            start_vec = handles[0]
            end_vec = handles[1]
            
            dx = end_vec['x'] - start_vec['x']
            dy = end_vec['y'] - start_vec['y']
            
            angle = (math.atan2(dy, dx) * 180 / math.pi) + 90
            
            stops = []
            for stop in fill['gradientStops']:
                color = _figma_color_to_css(stop['color'])
                position = f"{stop['position'] * 100}%"
                stops.append(f"{color} {position}")
            
            gradient_css = f"background: linear-gradient({angle:.2f}deg, {', '.join(stops)});"
            return [gradient_css]
            
        return []

    def _parse_strokes(self, strokes):
        """
        Parses the strokes array (borders).
        Returns a list of CSS style strings.
        """
        if not strokes:
            return []
        
        visible_strokes = [s for s in strokes if s.get('visible', True) and s.get('opacity', 1) > 0]
        if not visible_strokes:
            return []

        stroke = visible_strokes[0]
        weight = stroke.get('strokeWeight', 1)
        color = _figma_color_to_css(stroke.get('color'))
        
        return [f"border: {weight}px solid {color};"]
    
    def _parse_text_styles(self, style):
        """
        Parses the text style object.
        Returns a list of CSS style strings.
        """
        styles = []
        styles.append(f"font-family: \"{style.get('fontFamily', 'Inter')}\";") # Set font-family
        styles.append(f"font-size: {style.get('fontSize', 12)}px;")
        styles.append(f"font-weight: {style.get('fontWeight', 400)};")
        
        align = style.get('textAlignHorizontal', 'LEFT')
        styles.append(f"text-align: {align.lower()};")
        
        if 'lineHeightPx' in style:
            styles.append(f"line-height: {style['lineHeightPx']}px;")
        elif 'lineHeightPercent' in style:
            styles.append(f"line-height: {style['lineHeightPercent'] / 100.0};")
            
        return styles

    def convert(self, target_frame_name):
        """
        Public method to start the conversion process.
        """
        if not self.figma_json:
            self.fetch_file()
            if not self.figma_json:
                return

        target_frame = _find_node_by_name(self.figma_json['document'], target_frame_name)
        
        if not target_frame:
            print(f"Error: Could not find a frame named '{target_frame_name}'")
            return

        print(f"Converting frame: '{target_frame_name}'...")
        self.css_rules = []
        self.global_css = []
        
        self.global_css.append("html, body { height: 100%; margin: 0; display: flex; justify-content: center; align-items: center; background-color: #1a1a1a; }")
        self.global_css.append("body { overflow: hidden; }")
        
        html_body = self._traverse(target_frame, target_frame)
        
        css_string = "\n".join(self.global_css + self.css_rules)
        
        # --- HTML Generation ---
        # This section now includes the Google Font link
        final_html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{target_frame_name}</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        /* Basic reset */
        body, div, p, h1, h2, span, button {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            line-height: normal;
        }}
        /* Generated Styles */
        {css_string}
    </style>
</head>
<body>
    {html_body}
</body>
</html>
        """
        
        with open("output.html", "w", encoding="utf-8") as f:
            f.write(final_html)
        
        print("\nConversion complete! Check 'output.html'.")

    def _traverse(self, node, parent_node):
        """
        Recursively traverses a node and its children, generating HTML and CSS.
        """
        if node.get('visible', True) is False or node.get('opacity', 1) == 0:
            return ""

        class_name = f"node-{node['id'].replace(':', '-')}"
        self._generate_css_rule(node, parent_node, class_name)
        
        content = ""
        child_html = ""
        tag = 'div'
        
        if node['type'] == 'TEXT':
            content = node.get('characters', '')
            font_size = node.get('style', {}).get('fontSize', 12)
            if font_size >= 32:
                tag = 'h1'
            elif font_size >= 20:
                tag = 'h2'
            else:
                tag = 'p'
        elif 'children' in node:
            for child in node['children']:
                child_html += self._traverse(child, node)
        
        return f'<{tag} class="{class_name}">{content}{child_html}</{tag}>'

    def _generate_css_rule(self, node, parent_node, class_name):
        """
        Generates the CSS rule string for a single node.
        """
        styles = []
        
        # --- 1. Sizing ---
        # *** REVERT TO ORIGINAL LOGIC: Apply width/height to all nodes ***
        bbox = node.get('absoluteBoundingBox', {})
        if bbox:
            styles.append(f"width: {round(bbox['width'], 2)}px;")
            styles.append(f"height: {round(bbox['height'], 2)}px;")

        # --- 2. My Position (relative to parent) ---
        parent_layout_mode = parent_node.get('layoutMode', 'NONE')

        if node['id'] == parent_node['id']:
            styles.append("position: relative;") 
        elif parent_layout_mode == 'NONE':
            parent_bbox = parent_node.get('absoluteBoundingBox', {'x': 0, 'y': 0})
            top = bbox.get('y', 0) - parent_bbox.get('y', 0)
            left = bbox.get('x', 0) - parent_bbox.get('x', 0)
            styles.append("position: absolute;")
            styles.append(f"top: {round(top, 2)}px;")
            styles.append(f"left: {round(left, 2)}px;")

        # --- 3. My Children's Context (My own layout) ---
        if node['type'] in ('FRAME', 'INSTANCE', 'GROUP', 'COMPONENT'):
            layout_mode = node.get('layoutMode', 'NONE')
            
            # Auto-Layout (Flexbox)
            if layout_mode == 'VERTICAL' or layout_mode == 'HORIZONTAL':
                styles.append("display: flex;")
                styles.append(f"flex-direction: {'column' if layout_mode == 'VERTICAL' else 'row'};")
                styles.append(f"gap: {node.get('itemSpacing', 0)}px;")
                
                # *** FIX: Add alignment properties for flex containers ***
                justify = _map_figma_alignment_to_css(node.get('primaryAxisAlignItems', 'MIN'))
                align = _map_figma_alignment_to_css(node.get('counterAxisAlignItems', 'MIN'))
                styles.append(f"justify-content: {justify};")
                styles.append(f"align-items: {align};")
                
                padding_top = node.get('paddingTop', 0)
                padding_right = node.get('paddingRight', 0)
                padding_bottom = node.get('paddingBottom', 0)
                padding_left = node.get('paddingLeft', 0)
                if any([padding_top, padding_right, padding_bottom, padding_left]):
                    styles.append(f"padding: {padding_top}px {padding_right}px {padding_bottom}px {padding_left}px;")

            # Absolute positioning context
            else:
                if node['id'] != parent_node['id']:
                    styles.append("position: relative;")
        
        # --- 4. Styles (Fills, Strokes, etc.) ---
        if node['type'] != 'TEXT':
            styles.extend(self._parse_fills(node.get('fills', [])))
        
        styles.extend(self._parse_strokes(node.get('strokes', [])))
        
        # --- 5. Text Styles ---
        if node['type'] == 'TEXT':
            visible_fills = [f for f in node.get('fills', []) if f.get('visible', True) and f.get('opacity', 1) > 0]
            if visible_fills:
                styles.append(f"color: {_figma_color_to_css(visible_fills[0]['color'])};")
            styles.extend(self._parse_text_styles(node.get('style', {})))
            
            # *** ADD THIS ONE LINE TO FIX WRAPPING ***
            styles.append("white-space: nowrap;")

        # --- 6. Corner Radius ---
        if 'cornerRadius' in node:
            styles.append(f"border-radius: {node['cornerRadius']}px;")
        elif 'rectangleCornerRadii' in node and node['rectangleCornerRadii']:
             radii = [f"{r}px" for r in node['rectangleCornerRadii']]
             styles.append(f"border-radius: {' '.join(radii)};")
        
        # --- Assemble the rule ---
        if styles:
            rule = f".{class_name} {{\n    " + "\n    ".join(styles) + "\n}"
            self.css_rules.append(rule)

# --- Main execution ---
if __name__ == "__main__":
    
    # 1. Set your Figma Personal Access Token as an environment variable
    #    *** DO NOT PASTE IT HERE. ***
    #    On Mac/Linux: export FIGMA_TOKEN="your_token_here"
    #    On Windows:   $env:FIGMA_TOKEN="your_token_here"
    FIGMA_TOKEN = os.environ.get("FIGMA_TOKEN")
    
    if not FIGMA_TOKEN:
        print("Error: FIGMA_TOKEN environment variable not set.")
        print("Please set it and try again.")
    else:
        # 2. Set your File Key from the URL
        FILE_KEY = "MxMXpjiLPbdHlratvH0Wdy"

        # 3. Set the name of the Frame you want to convert
        TARGET_FRAME_NAME = "Frame" 

        converter = FigmaConverter(file_key=FILE_KEY, token=FIGMA_TOKEN)
        converter.convert(TARGET_FRAME_NAME)