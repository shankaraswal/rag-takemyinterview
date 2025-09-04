import React, { useState, useEffect } from 'react';
import { clsx } from 'clsx';
import {
    MapPinIcon,
    GlobeIcon,
    HomeIcon,
    BuildingOfficeIcon,
    PlusIcon,
    XIcon,
    SearchIcon
} from 'lucide-react';
import { Button } from '../ui/Button';
import { Input } from '../ui/Input';
import { Select } from '../ui/Select';
import { LocationPreference, LocationType, WorkMode } from '../../types';

interface LocationPreferencesProps {
    preferences: LocationPreference[];
    onPreferencesChange: (preferences: LocationPreference[]) => void;
    workMode: WorkMode;
    onWorkModeChange: (mode: WorkMode) => void;
    className?: string;
}

interface CityOption {
    name: string;
    state: string;
    country: string;
    population?: number;
}

// Popular cities for suggestions
const POPULAR_CITIES: CityOption[] = [
    { name: 'New York', state: 'NY', country: 'USA', population: 8336817 },
    { name: 'San Francisco', state: 'CA', country: 'USA', population: 873965 },
    { name: 'Los Angeles', state: 'CA', country: 'USA', population: 3979576 },
    { name: 'Seattle', state: 'WA', country: 'USA', population: 753675 },
    { name: 'Austin', state: 'TX', country: 'USA', population: 978908 },
    { name: 'Boston', state: 'MA', country: 'USA', population: 692600 },
    { name: 'Chicago', state: 'IL', country: 'USA', population: 2693976 },
    { name: 'Denver', state: 'CO', country: 'USA', population: 715522 },
    { name: 'Atlanta', state: 'GA', country: 'USA', population: 498715 },
    { name: 'Miami', state: 'FL', country: 'USA', population: 442241 },
    { name: 'Portland', state: 'OR', country: 'USA', population: 652503 },
    { name: 'Washington', state: 'DC', country: 'USA', population: 705749 },
    { name: 'London', state: 'England', country: 'UK', population: 9648110 },
    { name: 'Toronto', state: 'ON', country: 'Canada', population: 2930000 },
    { name: 'Vancouver', state: 'BC', country: 'Canada', population: 675218 },
    { name: 'Berlin', state: 'Berlin', country: 'Germany', population: 3669491 },
    { name: 'Amsterdam', state: 'North Holland', country: 'Netherlands', population: 872680 },
    { name: 'Paris', state: 'Île-de-France', country: 'France', population: 2161000 },
    { name: 'Tokyo', state: 'Tokyo', country: 'Japan', population: 13960000 },
    { name: 'Singapore', state: 'Singapore', country: 'Singapore', population: 5850342 },
    { name: 'Sydney', state: 'NSW', country: 'Australia', population: 5312163 },
    { name: 'Melbourne', state: 'VIC', country: 'Australia', population: 5078193 }
];

const WORK_MODE_OPTIONS = [
    {
        value: WorkMode.REMOTE,
        label: 'Remote Only',
        description: 'Work from anywhere',
        icon: <HomeIcon className="w-5 h-5" />
    },
    {
        value: WorkMode.HYBRID,
        label: 'Hybrid',
        description: 'Mix of remote and office',
        icon: <BuildingOfficeIcon className="w-5 h-5" />
    },
    {
        value: WorkMode.ONSITE,
        label: 'On-site',
        description: 'Office-based work',
        icon: <BuildingOfficeIcon className="w-5 h-5" />
    }
];

const LOCATION_TYPE_OPTIONS = [
    { value: LocationType.SPECIFIC_CITY, label: 'Specific City' },
    { value: LocationType.STATE_WIDE, label: 'Anywhere in State/Province' },
    { value: LocationType.COUNTRY_WIDE, label: 'Anywhere in Country' },
    { value: LocationType.REMOTE_ONLY, label: 'Remote Only' },
    { value: LocationType.HYBRID, label: 'Hybrid (Remote + Office)' },
    { value: LocationType.FLEXIBLE, label: 'Flexible' }
];

export const LocationPreferences: React.FC<LocationPreferencesProps> = ({
    preferences,
    onPreferencesChange,
    workMode,
    onWorkModeChange,
    className
}) => {
    const [searchQuery, setSearchQuery] = useState('');
    const [filteredCities, setFilteredCities] = useState<CityOption[]>([]);
    const [showSuggestions, setShowSuggestions] = useState(false);

    useEffect(() => {
        if (searchQuery.length >= 2) {
            const filtered = POPULAR_CITIES.filter(city =>
                city.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
                city.state.toLowerCase().includes(searchQuery.toLowerCase()) ||
                city.country.toLowerCase().includes(searchQuery.toLowerCase())
            ).slice(0, 10);
            setFilteredCities(filtered);
            setShowSuggestions(true);
        } else {
            setFilteredCities([]);
            setShowSuggestions(false);
        }
    }, [searchQuery]);

    const addLocationPreference = (preference?: Partial<LocationPreference>) => {
        const newPreference: LocationPreference = {
            type: LocationType.SPECIFIC_CITY,
            city: '',
            state: '',
            country: 'USA',
            radius: 25,
            isRemote: false,
            isHybrid: false,
            ...preference
        };

        onPreferencesChange([...preferences, newPreference]);
    };

    const updateLocationPreference = (index: number, updates: Partial<LocationPreference>) => {
        const updated = preferences.map((pref, i) =>
            i === index ? { ...pref, ...updates } : pref
        );
        onPreferencesChange(updated);
    };

    const removeLocationPreference = (index: number) => {
        const updated = preferences.filter((_, i) => i !== index);
        onPreferencesChange(updated);
    };

    const addCityFromSuggestion = (city: CityOption) => {
        addLocationPreference({
            type: LocationType.SPECIFIC_CITY,
            city: city.name,
            state: city.state,
            country: city.country
        });
        setSearchQuery('');
        setShowSuggestions(false);
    };

    const getLocationDisplayText = (preference: LocationPreference): string => {
        switch (preference.type) {
            case LocationType.SPECIFIC_CITY:
                return `${preference.city}, ${preference.state}${preference.radius ? ` (${preference.radius} mi radius)` : ''}`;
            case LocationType.STATE_WIDE:
                return `Anywhere in ${preference.state}`;
            case LocationType.COUNTRY_WIDE:
                return `Anywhere in ${preference.country}`;
            case LocationType.REMOTE_ONLY:
                return 'Remote Only';
            case LocationType.HYBRID:
                return 'Hybrid (Remote + Office)';
            case LocationType.FLEXIBLE:
                return 'Flexible Location';
            default:
                return 'Unknown';
        }
    };

    return (
        <div className={clsx('space-y-6', className)}>
            {/* Work Mode Selection */}
            <div>
                <h3 className="text-lg font-medium text-gray-900 mb-4">Work Mode Preference</h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    {WORK_MODE_OPTIONS.map((option) => (
                        <button
                            key={option.value}
                            onClick={() => onWorkModeChange(option.value)}
                            className={clsx(
                                'p-4 border-2 rounded-lg text-left transition-all hover:shadow-md',
                                workMode === option.value
                                    ? 'border-blue-500 bg-blue-50 text-blue-900'
                                    : 'border-gray-200 hover:border-gray-300'
                            )}
                        >
                            <div className="flex items-center space-x-3">
                                <div className={clsx(
                                    'flex-shrink-0',
                                    workMode === option.value ? 'text-blue-600' : 'text-gray-400'
                                )}>
                                    {option.icon}
                                </div>
                                <div>
                                    <h4 className="font-medium">{option.label}</h4>
                                    <p className="text-sm text-gray-600">{option.description}</p>
                                </div>
                            </div>
                        </button>
                    ))}
                </div>
            </div>

            {/* Location Preferences */}
            {workMode !== WorkMode.REMOTE && (
                <div>
                    <div className="flex items-center justify-between mb-4">
                        <h3 className="text-lg font-medium text-gray-900">Location Preferences</h3>
                        <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={() => addLocationPreference()}
                            className="flex items-center"
                        >
                            <PlusIcon className="w-4 h-4 mr-2" />
                            Add Location
                        </Button>
                    </div>

                    {/* Quick City Search */}
                    <div className="relative mb-4">
                        <div className="relative">
                            <SearchIcon className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-gray-400" />
                            <Input
                                type="text"
                                placeholder="Search for cities (e.g., San Francisco, New York)..."
                                value={searchQuery}
                                onChange={(e) => setSearchQuery(e.target.value)}
                                className="pl-10"
                            />
                        </div>

                        {/* City Suggestions */}
                        {showSuggestions && filteredCities.length > 0 && (
                            <div className="absolute z-10 w-full mt-1 bg-white border border-gray-200 rounded-md shadow-lg max-h-60 overflow-y-auto">
                                {filteredCities.map((city, index) => (
                                    <button
                                        key={index}
                                        onClick={() => addCityFromSuggestion(city)}
                                        className="w-full px-4 py-2 text-left hover:bg-gray-50 flex items-center justify-between"
                                    >
                                        <div>
                                            <div className="font-medium text-gray-900">
                                                {city.name}, {city.state}
                                            </div>
                                            <div className="text-sm text-gray-500">
                                                {city.country}
                                                {city.population && (
                                                    <span className="ml-2">
                                                        Pop: {city.population.toLocaleString()}
                                                    </span>
                                                )}
                                            </div>
                                        </div>
                                        <MapPinIcon className="w-4 h-4 text-gray-400" />
                                    </button>
                                ))}
                            </div>
                        )}
                    </div>

                    {/* Current Location Preferences */}
                    <div className="space-y-4">
                        {preferences.map((preference, index) => (
                            <LocationPreferenceItem
                                key={index}
                                preference={preference}
                                onUpdate={(updates) => updateLocationPreference(index, updates)}
                                onRemove={() => removeLocationPreference(index)}
                            />
                        ))}

                        {preferences.length === 0 && (
                            <div className="text-center py-8 text-gray-500">
                                <MapPinIcon className="w-12 h-12 mx-auto mb-4 text-gray-300" />
                                <p>No location preferences added yet.</p>
                                <p className="text-sm">Add locations where you'd like to work.</p>
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* Remote Work Info */}
            {workMode === WorkMode.REMOTE && (
                <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
                    <div className="flex items-center space-x-3">
                        <GlobeIcon className="w-6 h-6 text-blue-600" />
                        <div>
                            <h4 className="font-medium text-blue-900">Remote Work Selected</h4>
                            <p className="text-sm text-blue-700">
                                You've selected remote work. Location preferences are not needed for remote positions.
                            </p>
                        </div>
                    </div>
                </div>
            )}

            {/* Hybrid Work Info */}
            {workMode === WorkMode.HYBRID && preferences.length > 0 && (
                <div className="p-4 bg-yellow-50 border border-yellow-200 rounded-lg">
                    <div className="flex items-center space-x-3">
                        <BuildingOfficeIcon className="w-6 h-6 text-yellow-600" />
                        <div>
                            <h4 className="font-medium text-yellow-900">Hybrid Work Selected</h4>
                            <p className="text-sm text-yellow-700">
                                For hybrid positions, you'll need to be within commuting distance of the office locations.
                            </p>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
};

// Individual Location Preference Item Component
interface LocationPreferenceItemProps {
    preference: LocationPreference;
    onUpdate: (updates: Partial<LocationPreference>) => void;
    onRemove: () => void;
}

const LocationPreferenceItem: React.FC<LocationPreferenceItemProps> = ({
    preference,
    onUpdate,
    onRemove
}) => {
    const [isExpanded, setIsExpanded] = useState(false);

    return (
        <div className="border border-gray-200 rounded-lg p-4 bg-white">
            <div className="flex items-center justify-between">
                <div className="flex items-center space-x-3 flex-1">
                    <MapPinIcon className="w-5 h-5 text-gray-400" />
                    <div className="flex-1">
                        <div className="font-medium text-gray-900">
                            {preference.type === LocationType.SPECIFIC_CITY && preference.city
                                ? `${preference.city}, ${preference.state}`
                                : 'New Location Preference'
                            }
                        </div>
                        <div className="text-sm text-gray-500">
                            {LOCATION_TYPE_OPTIONS.find(opt => opt.value === preference.type)?.label}
                        </div>
                    </div>
                </div>

                <div className="flex items-center space-x-2">
                    <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        onClick={() => setIsExpanded(!isExpanded)}
                    >
                        {isExpanded ? 'Collapse' : 'Edit'}
                    </Button>
                    <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        onClick={onRemove}
                        className="text-red-600 hover:text-red-700"
                    >
                        <XIcon className="w-4 h-4" />
                    </Button>
                </div>
            </div>

            {isExpanded && (
                <div className="mt-4 pt-4 border-t border-gray-200 space-y-4">
                    {/* Location Type */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-2">
                            Location Type
                        </label>
                        <Select
                            value={preference.type}
                            onValueChange={(value) => onUpdate({ type: value as LocationType })}
                        >
                            {LOCATION_TYPE_OPTIONS.map(option => (
                                <option key={option.value} value={option.value}>
                                    {option.label}
                                </option>
                            ))}
                        </Select>
                    </div>

                    {/* Specific City Fields */}
                    {preference.type === LocationType.SPECIFIC_CITY && (
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                            <div>
                                <label className="block text-sm font-medium text-gray-700 mb-2">
                                    City
                                </label>
                                <Input
                                    type="text"
                                    value={preference.city || ''}
                                    onChange={(e) => onUpdate({ city: e.target.value })}
                                    placeholder="e.g., San Francisco"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 mb-2">
                                    State/Province
                                </label>
                                <Input
                                    type="text"
                                    value={preference.state || ''}
                                    onChange={(e) => onUpdate({ state: e.target.value })}
                                    placeholder="e.g., CA"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 mb-2">
                                    Country
                                </label>
                                <Select
                                    value={preference.country || 'USA'}
                                    onValueChange={(value) => onUpdate({ country: value })}
                                >
                                    <option value="USA">United States</option>
                                    <option value="Canada">Canada</option>
                                    <option value="UK">United Kingdom</option>
                                    <option value="Germany">Germany</option>
                                    <option value="France">France</option>
                                    <option value="Netherlands">Netherlands</option>
                                    <option value="Australia">Australia</option>
                                    <option value="Japan">Japan</option>
                                    <option value="Singapore">Singapore</option>
                                </Select>
                            </div>
                        </div>
                    )}

                    {/* State-wide Fields */}
                    {preference.type === LocationType.STATE_WIDE && (
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            <div>
                                <label className="block text-sm font-medium text-gray-700 mb-2">
                                    State/Province
                                </label>
                                <Input
                                    type="text"
                                    value={preference.state || ''}
                                    onChange={(e) => onUpdate({ state: e.target.value })}
                                    placeholder="e.g., California"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-700 mb-2">
                                    Country
                                </label>
                                <Select
                                    value={preference.country || 'USA'}
                                    onValueChange={(value) => onUpdate({ country: value })}
                                >
                                    <option value="USA">United States</option>
                                    <option value="Canada">Canada</option>
                                    <option value="UK">United Kingdom</option>
                                    <option value="Germany">Germany</option>
                                    <option value="Australia">Australia</option>
                                </Select>
                            </div>
                        </div>
                    )}

                    {/* Country-wide Fields */}
                    {preference.type === LocationType.COUNTRY_WIDE && (
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Country
                            </label>
                            <Select
                                value={preference.country || 'USA'}
                                onValueChange={(value) => onUpdate({ country: value })}
                            >
                                <option value="USA">United States</option>
                                <option value="Canada">Canada</option>
                                <option value="UK">United Kingdom</option>
                                <option value="Germany">Germany</option>
                                <option value="France">France</option>
                                <option value="Netherlands">Netherlands</option>
                                <option value="Australia">Australia</option>
                                <option value="Japan">Japan</option>
                                <option value="Singapore">Singapore</option>
                            </Select>
                        </div>
                    )}

                    {/* Radius for specific cities */}
                    {preference.type === LocationType.SPECIFIC_CITY && (
                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">
                                Search Radius (miles)
                            </label>
                            <Select
                                value={preference.radius?.toString() || '25'}
                                onValueChange={(value) => onUpdate({ radius: parseInt(value) })}
                            >
                                <option value="10">10 miles</option>
                                <option value="25">25 miles</option>
                                <option value="50">50 miles</option>
                                <option value="100">100 miles</option>
                                <option value="200">200 miles</option>
                            </Select>
                        </div>
                    )}

                    {/* Remote/Hybrid Options */}
                    {(preference.type === LocationType.HYBRID || preference.type === LocationType.FLEXIBLE) && (
                        <div className="space-y-3">
                            <div className="flex items-center space-x-3">
                                <input
                                    type="checkbox"
                                    id={`remote-${preference.type}`}
                                    checked={preference.isRemote || false}
                                    onChange={(e) => onUpdate({ isRemote: e.target.checked })}
                                    className="rounded border-gray-300"
                                />
                                <label htmlFor={`remote-${preference.type}`} className="text-sm text-gray-700">
                                    Open to fully remote positions
                                </label>
                            </div>
                            <div className="flex items-center space-x-3">
                                <input
                                    type="checkbox"
                                    id={`hybrid-${preference.type}`}
                                    checked={preference.isHybrid || false}
                                    onChange={(e) => onUpdate({ isHybrid: e.target.checked })}
                                    className="rounded border-gray-300"
                                />
                                <label htmlFor={`hybrid-${preference.type}`} className="text-sm text-gray-700">
                                    Open to hybrid positions
                                </label>
                            </div>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
};