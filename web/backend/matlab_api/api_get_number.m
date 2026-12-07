function value = api_get_number(source, name, default)
% API_GET_NUMBER - Lit un parametre numerique optionnel dans une struct.
%
%   value = api_get_number(source, name, default)
%
%   Retourne default si le champ est absent ou vide (JSON null).
%   Leve IHS:invalidParams si le champ n'est pas un nombre reel fini.

if isstruct(source) && isfield(source, name) && ~isempty(source.(name))
    value = source.(name);
    if ~(isnumeric(value) && isscalar(value) && isreal(value) && isfinite(value))
        error('IHS:invalidParams', ...
            'Parametre "%s" invalide : un nombre fini est attendu.', name);
    end
    value = double(value);
else
    value = default;
end

end
